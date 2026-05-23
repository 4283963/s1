package com.guji.controller;

import com.guji.dto.ImageMetadataUpdateDto;
import com.guji.dto.ProcessRequestDto;
import com.guji.dto.ProcessResultDto;
import com.guji.entity.ImageRecord;
import com.guji.entity.ProcessingStatus;
import com.guji.service.ImageRecordService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;

@RestController
@RequestMapping("/images")
@RequiredArgsConstructor
public class ImageRecordController {

    private final ImageRecordService service;

    @PostMapping(value = "/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<ImageRecord> upload(
            @RequestParam("file") MultipartFile file,
            @RequestParam(required = false) String bookName,
            @RequestParam(required = false) String volumeNumber,
            @RequestParam(required = false) Integer pageNumber,
            @RequestParam(required = false) String description) {

        ImageRecord record = service.upload(
                file, bookName, volumeNumber, pageNumber, description);
        return ResponseEntity.status(HttpStatus.CREATED).body(record);
    }

    @PostMapping("/{imageId}/process")
    public ResponseEntity<ProcessResultDto> process(
            @PathVariable String imageId,
            @RequestBody(required = false) ProcessRequestDto request) {

        ProcessResultDto result = service.process(
                imageId,
                request != null ? request : new ProcessRequestDto());
        return ResponseEntity.ok(result);
    }

    @GetMapping
    public ResponseEntity<List<ImageRecord>> listAll() {
        return ResponseEntity.ok(service.findAll());
    }

    @GetMapping("/{imageId}")
    public ResponseEntity<ImageRecord> getByImageId(@PathVariable String imageId) {
        return ResponseEntity.ok(service.findByImageId(imageId));
    }

    @GetMapping("/status/{status}")
    public ResponseEntity<List<ImageRecord>> listByStatus(
            @PathVariable ProcessingStatus status) {
        return ResponseEntity.ok(service.findByStatus(status));
    }

    @PatchMapping("/{imageId}/metadata")
    public ResponseEntity<ImageRecord> updateMetadata(
            @PathVariable String imageId,
            @Valid @RequestBody ImageMetadataUpdateDto dto) {
        return ResponseEntity.ok(service.updateMetadata(imageId, dto));
    }

    @DeleteMapping("/{imageId}")
    public ResponseEntity<Void> delete(@PathVariable String imageId) {
        service.delete(imageId);
        return ResponseEntity.noContent().build();
    }
}
