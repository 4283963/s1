from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Body
from fastapi.responses import FileResponse, StreamingResponse
import cv2
import numpy as np
import uuid
from pathlib import Path
import aiofiles
from PIL import Image
import io
import gc
from pydantic import BaseModel
from typing import List, Tuple

from app.config import (
    UPLOAD_DIR, PROCESSED_DIR, TILE_DIR,
    TILE_SIZE, SUPPORTED_FORMATS, MAX_FULL_LOAD_MB
)
from app.processors.enhancer import (
    enhance_contrast, remove_background
)
from app.processors.seal_extractor import extract_red_seal, extract_red_seal_polygon

router = APIRouter(prefix="/api/image", tags=["image"])


@router.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    ext = Path(file.filename).suffix.lower()
    if ext not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的格式: {ext}，支持格式: {SUPPORTED_FORMATS}"
        )

    image_id = str(uuid.uuid4())
    filename = f"{image_id}{ext}"
    filepath = UPLOAD_DIR / filename

    total_size = 0
    async with aiofiles.open(filepath, "wb") as buffer:
        while chunk := await file.read(8192):
            await buffer.write(chunk)
            total_size += len(chunk)

    width, height = _get_image_size(filepath, ext)

    return {
        "imageId": image_id,
        "filename": filename,
        "width": width,
        "height": height,
        "format": ext.lstrip("."),
        "size": filepath.stat().st_size
    }


@router.post("/process/{image_id}")
async def process_image(
    image_id: str,
    contrast_clip: float = Query(default=2.0, ge=1.0, le=10.0),
    bg_morph_size: int = Query(default=15, ge=3, le=51)
):
    src_path = _find_upload(image_id)
    if not src_path:
        raise HTTPException(status_code=404, detail="图片不存在")

    file_size_mb = src_path.stat().st_size / (1024 * 1024)

    if file_size_mb <= MAX_FULL_LOAD_MB:
        await _process_full_image(
            image_id, src_path, contrast_clip, bg_morph_size
        )
    else:
        await _process_tiled(
            image_id, src_path, contrast_clip, bg_morph_size
        )

    width, height = _get_image_size(src_path, src_path.suffix)
    cols = (width + TILE_SIZE - 1) // TILE_SIZE
    rows = (height + TILE_SIZE - 1) // TILE_SIZE

    processed_filename = f"{image_id}_processed.jpg"
    return {
        "imageId": image_id,
        "processedFile": processed_filename,
        "width": width,
        "height": height,
        "tileSize": TILE_SIZE,
        "cols": cols,
        "rows": rows
    }


@router.get("/tile/{image_id}/{level}/{row}/{col}")
async def get_tile(
    image_id: str,
    level: int,
    row: int,
    col: int,
    original: bool = Query(default=False)
):
    tile_folder = "original" if original else "processed"
    tile_path = TILE_DIR / image_id / tile_folder / str(level) / f"r{row}_c{col}.jpg"

    if not tile_path.exists():
        raise HTTPException(status_code=404, detail="瓦片不存在")

    return FileResponse(tile_path, media_type="image/jpeg")


@router.get("/tiles-meta/{image_id}")
async def get_tiles_meta(image_id: str):
    src_path = _find_upload(image_id)
    if not src_path:
        raise HTTPException(status_code=404, detail="图片不存在")

    width, height = _get_image_size(src_path, src_path.suffix)
    return {
        "imageId": image_id,
        "width": width,
        "height": height,
        "tileSize": TILE_SIZE,
        "levels": _compute_pyramid_levels(width, height, TILE_SIZE)
    }


@router.get("/download/{image_id}")
async def download_processed(image_id: str):
    processed_path = PROCESSED_DIR / f"{image_id}_processed.jpg"
    if processed_path.exists():
        return FileResponse(
            processed_path,
            media_type="image/jpeg",
            filename=f"{image_id}_processed.jpg"
        )
    raise HTTPException(status_code=404, detail="处理后图片不存在")


@router.delete("/{image_id}")
async def delete_image(image_id: str):
    for ext in SUPPORTED_FORMATS:
        (UPLOAD_DIR / f"{image_id}{ext}").unlink(missing_ok=True)
        (PROCESSED_DIR / f"{image_id}_processed{ext}").unlink(missing_ok=True)
    (PROCESSED_DIR / f"{image_id}_processed.jpg").unlink(missing_ok=True)

    import shutil
    tile_folder = TILE_DIR / image_id
    if tile_folder.exists():
        shutil.rmtree(tile_folder)

    return {"success": True}


async def _process_full_image(image_id, src_path, contrast_clip, bg_morph_size):
    img = cv2.imdecode(
        np.fromfile(src_path, dtype=np.uint8), cv2.IMREAD_COLOR
    )
    if img is None:
        raise HTTPException(status_code=500, detail="图片解码失败")

    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_channel, a, b = cv2.split(lab)
    l_channel = enhance_contrast(l_channel, clip_limit=contrast_clip)
    lab = cv2.merge([l_channel, a, b])
    img = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

    img = remove_background(img, morph_size=bg_morph_size)

    out_path = PROCESSED_DIR / f"{image_id}_processed.jpg"
    cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(out_path)

    _generate_tiles_for_image(img, image_id)
    del img
    gc.collect()


async def _process_tiled(image_id, src_path, contrast_clip, bg_morph_size):
    pil_img = Image.open(src_path)
    width, height = pil_img.size

    tile_dir = TILE_DIR / image_id / "processed"
    tile_dir.mkdir(parents=True, exist_ok=True)

    tile_level0_dir = tile_dir / "0"
    tile_level0_dir.mkdir(parents=True, exist_ok=True)

    processed_parts = []

    for y in range(0, height, TILE_SIZE):
        row_parts = []
        for x in range(0, width, TILE_SIZE):
            box = (x, y, min(x + TILE_SIZE, width), min(y + TILE_SIZE, height))
            tile = pil_img.crop(box)

            tile_np = cv2.cvtColor(np.array(tile), cv2.COLOR_RGB2BGR)

            lab = cv2.cvtColor(tile_np, cv2.COLOR_BGR2LAB)
            l_channel, a_ch, b_ch = cv2.split(lab)
            l_channel = enhance_contrast(l_channel, clip_limit=contrast_clip)
            lab = cv2.merge([l_channel, a_ch, b_ch])
            tile_np = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            tile_np = remove_background(tile_np, morph_size=bg_morph_size)

            row_parts.append(tile_np)

            tile_rgb = cv2.cvtColor(tile_np, cv2.COLOR_BGR2RGB)
            tile_img = Image.fromarray(tile_rgb)

            if tile_img.width < TILE_SIZE or tile_img.height < TILE_SIZE:
                padded = Image.new("RGB", (TILE_SIZE, TILE_SIZE), (0, 0, 0))
                padded.paste(tile_img, (0, 0))
                tile_img = padded

            tile_path = tile_level0_dir / f"r{y // TILE_SIZE}_c{x // TILE_SIZE}.jpg"
            tile_img.save(tile_path, "JPEG", quality=95)

            del tile_np, tile_img, tile
            gc.collect()

        processed_parts.append(row_parts)

    pil_img.close()
    gc.collect()

    _build_processed_image_from_tiles(
        image_id, width, height, TILE_SIZE, contrast_clip, bg_morph_size
    )

    _generate_pyramid_tiles(image_id, width, height, TILE_SIZE)


def _build_processed_image_from_tiles(
    image_id, width, height, tile_size, contrast_clip, bg_morph_size
):
    cols = (width + tile_size - 1) // tile_size
    rows = (height + tile_size - 1) // tile_size

    src_path = _find_upload(image_id)
    if not src_path:
        return

    out_path = PROCESSED_DIR / f"{image_id}_processed.jpg"

    if cols * rows > 64:
        _build_large_image(
            src_path, out_path, width, height, tile_size,
            contrast_clip, bg_morph_size
        )
    else:
        _build_full_image(
            src_path, out_path, width, height,
            contrast_clip, bg_morph_size
        )


def _build_full_image(src_path, out_path, width, height, contrast_clip, bg_morph_size):
    img = cv2.imdecode(
        np.fromfile(src_path, dtype=np.uint8), cv2.IMREAD_COLOR
    )
    if img is None:
        return

    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_channel, a, b = cv2.split(lab)
    l_channel = enhance_contrast(l_channel, clip_limit=contrast_clip)
    lab = cv2.merge([l_channel, a, b])
    img = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    img = remove_background(img, morph_size=bg_morph_size)

    cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(out_path)
    del img
    gc.collect()


def _build_large_image(
    src_path, out_path, width, height, tile_size, contrast_clip, bg_morph_size
):
    pil_img = Image.open(src_path)

    result_img = Image.new("RGB", (width, height))

    for y in range(0, height, tile_size):
        for x in range(0, width, tile_size):
            box = (x, y, min(x + tile_size, width), min(y + tile_size, height))
            tile = pil_img.crop(box)

            tile_np = cv2.cvtColor(np.array(tile), cv2.COLOR_RGB2BGR)

            lab = cv2.cvtColor(tile_np, cv2.COLOR_BGR2LAB)
            l_channel, a_ch, b_ch = cv2.split(lab)
            l_channel = enhance_contrast(l_channel, clip_limit=contrast_clip)
            lab = cv2.merge([l_channel, a_ch, b_ch])
            tile_np = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            tile_np = remove_background(tile_np, morph_size=bg_morph_size)

            tile_rgb = cv2.cvtColor(tile_np, cv2.COLOR_BGR2RGB)
            tile_img = Image.fromarray(tile_rgb)

            result_img.paste(tile_img, (x, y))

            del tile_np, tile_img, tile
            gc.collect()

    pil_img.close()

    result_img.save(out_path, "JPEG", quality=95)
    result_img.close()
    gc.collect()


def _generate_tiles_for_image(img, image_id, tile_size=TILE_SIZE):
    height, width = img.shape[:2]
    tile_dir = TILE_DIR / image_id / "processed"
    tile_dir.mkdir(parents=True, exist_ok=True)

    current = img.copy()
    level = 0

    while True:
        h, w = current.shape[:2]
        level_dir = tile_dir / str(level)
        level_dir.mkdir(parents=True, exist_ok=True)

        for r in range(0, h, tile_size):
            for c in range(0, w, tile_size):
                tile = current[r:r + tile_size, c:c + tile_size]
                if tile.shape[0] < tile_size or tile.shape[1] < tile_size:
                    padded = np.zeros((tile_size, tile_size, 3), dtype=np.uint8)
                    padded[:tile.shape[0], :tile.shape[1]] = tile
                    tile = padded
                cv2.imencode(".jpg", tile)[1].tofile(
                    level_dir / f"r{r // tile_size}_c{c // tile_size}.jpg"
                )

        if h <= tile_size and w <= tile_size:
            break

        current = cv2.resize(
            current,
            (max(1, w // 2), max(1, h // 2)),
            interpolation=cv2.INTER_AREA
        )
        level += 1

    del current
    gc.collect()


def _generate_pyramid_tiles(image_id, width, height, tile_size=TILE_SIZE):
    tile_dir = TILE_DIR / image_id / "processed"
    level0_dir = tile_dir / "0"

    if not level0_dir.exists():
        return

    cols = (width + tile_size - 1) // tile_size
    rows = (height + tile_size - 1) // tile_size

    current_width, current_height = width, height
    current_cols, current_rows = cols, rows
    level = 0

    while True:
        if current_width <= tile_size and current_height <= tile_size:
            break

        next_width = max(1, current_width // 2)
        next_height = max(1, current_height // 2)
        next_cols = (next_width + tile_size - 1) // tile_size
        next_rows = (next_height + tile_size - 1) // tile_size

        next_level_dir = tile_dir / str(level + 1)
        next_level_dir.mkdir(parents=True, exist_ok=True)

        for r in range(next_rows):
            for c in range(next_cols):
                composed = np.zeros((tile_size, tile_size, 3), dtype=np.uint8)

                for dr in range(2):
                    for dc in range(2):
                        src_r = r * 2 + dr
                        src_c = c * 2 + dc
                        if src_r < current_rows and src_c < current_cols:
                            src_tile_path = (
                                level0_dir if level == 0
                                else tile_dir / str(level)
                            ) / f"r{src_r}_c{src_c}.jpg"

                            if src_tile_path.exists():
                                src_tile = cv2.imdecode(
                                    np.fromfile(src_tile_path, dtype=np.uint8),
                                    cv2.IMREAD_COLOR
                                )
                                if src_tile is not None:
                                    half_size = tile_size // 2
                                    y_offset = dr * half_size
                                    x_offset = dc * half_size
                                    resized = cv2.resize(
                                        src_tile,
                                        (half_size, half_size),
                                        interpolation=cv2.INTER_AREA
                                    )
                                    composed[
                                        y_offset:y_offset + half_size,
                                        x_offset:x_offset + half_size
                                    ] = resized
                                    del src_tile, resized

                out_path = next_level_dir / f"r{r}_c{c}.jpg"
                cv2.imencode(".jpg", composed, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tofile(out_path)
                del composed
                gc.collect()

        current_width, current_height = next_width, next_height
        current_cols, current_rows = next_cols, next_rows
        level += 1

    gc.collect()


def _get_image_size(filepath, ext):
    try:
        with Image.open(filepath) as img:
            return img.size
    except Exception:
        pass

    try:
        img = cv2.imdecode(
            np.fromfile(filepath, dtype=np.uint8), cv2.IMREAD_COLOR
        )
        if img is not None:
            h, w = img.shape[:2]
            del img
            gc.collect()
            return w, h
    except Exception:
        pass

    return 0, 0


def _find_upload(image_id: str):
    for ext in SUPPORTED_FORMATS:
        p = UPLOAD_DIR / f"{image_id}{ext}"
        if p.exists():
            return p
    return None


def _compute_pyramid_levels(width: int, height: int, tile_size: int):
    levels = []
    w, h = width, height
    level = 0
    while True:
        cols = (w + tile_size - 1) // tile_size
        rows = (h + tile_size - 1) // tile_size
        levels.append({"level": level, "width": w, "height": h, "cols": cols, "rows": rows})
        if w <= tile_size and h <= tile_size:
            break
        w, h = max(1, w // 2), max(1, h // 2)
        level += 1
    return levels


class SealExtractRequest(BaseModel):
    roi: List[int] = None
    polygon: List[List[int]] = None


@router.post("/extract-seal/{image_id}")
async def extract_seal(
    image_id: str,
    request: SealExtractRequest = Body(...)
):
    src_path = _find_upload(image_id)
    if not src_path:
        raise HTTPException(status_code=404, detail="图片不存在")

    processed_path = PROCESSED_DIR / f"{image_id}_processed.jpg"
    if processed_path.exists():
        img = cv2.imdecode(
            np.fromfile(processed_path, dtype=np.uint8), cv2.IMREAD_COLOR
        )
    else:
        img = cv2.imdecode(
            np.fromfile(src_path, dtype=np.uint8), cv2.IMREAD_COLOR
        )

    if img is None:
        raise HTTPException(status_code=500, detail="图片读取失败")

    try:
        if request.polygon and len(request.polygon) >= 3:
            result = extract_red_seal_polygon(img, request.polygon)
        elif request.roi and len(request.roi) == 4:
            result = extract_red_seal(img, tuple(request.roi))
        else:
            result = extract_red_seal(img)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"印章提取失败: {str(e)}")

    seal_dir = PROCESSED_DIR / "seals"
    seal_dir.mkdir(parents=True, exist_ok=True)

    seal_id = str(uuid.uuid4())
    seal_filename = f"{image_id}_seal_{seal_id}.png"
    seal_path = seal_dir / seal_filename

    success, buf = cv2.imencode('.png', result)
    if not success:
        raise HTTPException(status_code=500, detail="印章保存失败")

    buf.tofile(seal_path)

    del img, result
    gc.collect()

    return {
        "sealId": seal_id,
        "filename": seal_filename,
        "width": result.shape[1],
        "height": result.shape[0],
        "downloadUrl": f"/api/image/download-seal/{seal_filename}"
    }


@router.get("/download-seal/{filename}")
async def download_seal(filename: str):
    seal_path = PROCESSED_DIR / "seals" / filename
    if not seal_path.exists():
        raise HTTPException(status_code=404, detail="印章不存在")

    return FileResponse(
        seal_path,
        media_type="image/png",
        filename=filename
    )


@router.get("/seals/{image_id}")
async def list_seals(image_id: str):
    seal_dir = PROCESSED_DIR / "seals"
    if not seal_dir.exists():
        return []

    seals = []
    for f in seal_dir.glob(f"{image_id}_seal_*.png"):
        try:
            img = cv2.imdecode(
                np.fromfile(f, dtype=np.uint8), cv2.IMREAD_UNCHANGED
            )
            if img is not None:
                h, w = img.shape[:2]
                seals.append({
                    "filename": f.name,
                    "width": w,
                    "height": h,
                    "created": f.stat().st_mtime
                })
                del img
        except Exception:
            pass

    seals.sort(key=lambda x: x["created"], reverse=True)
    return seals
