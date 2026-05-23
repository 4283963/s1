package com.guji.service;

import com.guji.dto.ImageMetadataUpdateDto;
import com.guji.dto.ProcessRequestDto;
import com.guji.dto.ProcessResultDto;
import com.guji.entity.ImageRecord;
import com.guji.entity.ProcessingStatus;
import com.guji.repository.ImageRecordRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestClient;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class ImageRecordService {

    private final ImageRecordRepository repository;
    private final RestClient restClient;

    @Value("${app.python-service.base-url}")
    private String pythonServiceBaseUrl;

    @Transactional
    public ImageRecord upload(MultipartFile file, String bookName,
                              String volumeNumber, Integer pageNumber,
                              String description) {
        String imageId = UUID.randomUUID().toString();

        Map<String, Object> uploadResult = restClient.post()
                .uri(pythonServiceBaseUrl + "/api/image/upload")
                .body(file.getResource())
                .retrieve()
                .body(Map.class);

        ImageRecord record = ImageRecord.builder()
                .imageId(imageId)
                .originalFilename(file.getOriginalFilename())
                .storedFilename((String) uploadResult.get("filename"))
                .format((String) uploadResult.get("format"))
                .width((Integer) uploadResult.get("width"))
                .height((Integer) uploadResult.get("height"))
                .fileSize((Long) uploadResult.get("size"))
                .processingStatus(ProcessingStatus.UPLOADED)
                .bookName(bookName)
                .volumeNumber(volumeNumber)
                .pageNumber(pageNumber)
                .description(description)
                .build();

        return repository.save(record);
    }

    @Transactional
    public ProcessResultDto process(String imageId, ProcessRequestDto request) {
        ImageRecord record = repository.findByImageId(imageId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "图片记录不存在"));

        record.setProcessingStatus(ProcessingStatus.PROCESSING);
        repository.save(record);

        Double clip = request.getContrastClip() != null
                ? request.getContrastClip() : 2.0;
        Integer morph = request.getBgMorphSize() != null
                ? request.getBgMorphSize() : 15;

        try {
            @SuppressWarnings("unchecked")
            Map<String, Object> result = restClient.post()
                    .uri(uriBuilder -> uriBuilder
                            .scheme("http")
                            .host("localhost")
                            .port(8000)
                            .path("/api/image/process/{imageId}")
                            .queryParam("contrast_clip", clip)
                            .queryParam("bg_morph_size", morph)
                            .build(imageId))
                    .retrieve()
                    .body(Map.class);

            record.setProcessingStatus(ProcessingStatus.PROCESSED);
            record.setProcessedFilename((String) result.get("processedFile"));
            record.setContrastClip(clip);
            record.setBgMorphSize(morph);
            record.setProcessedAt(LocalDateTime.now());
            repository.save(record);

            return ProcessResultDto.builder()
                    .imageId(imageId)
                    .processedFile((String) result.get("processedFile"))
                    .width((Integer) result.get("width"))
                    .height((Integer) result.get("height"))
                    .tileSize((Integer) result.get("tileSize"))
                    .cols((Integer) result.get("cols"))
                    .rows((Integer) result.get("rows"))
                    .build();

        } catch (Exception e) {
            log.error("处理图片失败: {}", imageId, e);
            record.setProcessingStatus(ProcessingStatus.FAILED);
            repository.save(record);
            throw new ResponseStatusException(
                    HttpStatus.INTERNAL_SERVER_ERROR, "图像处理失败");
        }
    }

    @Transactional(readOnly = true)
    public List<ImageRecord> findAll() {
        return repository.findAll();
    }

    @Transactional(readOnly = true)
    public ImageRecord findByImageId(String imageId) {
        return repository.findByImageId(imageId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "图片记录不存在"));
    }

    @Transactional
    public ImageRecord updateMetadata(String imageId,
                                      ImageMetadataUpdateDto dto) {
        ImageRecord record = findByImageId(imageId);
        if (dto.getBookName() != null) {
            record.setBookName(dto.getBookName());
        }
        if (dto.getVolumeNumber() != null) {
            record.setVolumeNumber(dto.getVolumeNumber());
        }
        if (dto.getPageNumber() != null) {
            record.setPageNumber(dto.getPageNumber());
        }
        if (dto.getDescription() != null) {
            record.setDescription(dto.getDescription());
        }
        return repository.save(record);
    }

    @Transactional
    public void delete(String imageId) {
        if (!repository.existsByImageId(imageId)) {
            throw new ResponseStatusException(
                    HttpStatus.NOT_FOUND, "图片记录不存在");
        }
        repository.deleteByImageId(imageId);
        try {
            restClient.delete()
                    .uri(pythonServiceBaseUrl + "/api/image/{imageId}", imageId)
                    .retrieve()
                    .toBodilessEntity();
        } catch (Exception e) {
            log.warn("删除 Python 侧文件失败: {}", imageId, e);
        }
    }

    @Transactional(readOnly = true)
    public List<ImageRecord> findByStatus(ProcessingStatus status) {
        return repository.findByProcessingStatus(status);
    }
}
