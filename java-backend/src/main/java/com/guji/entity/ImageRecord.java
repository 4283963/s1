package com.guji.entity;

import jakarta.persistence.*;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;
import lombok.Builder;

import java.time.LocalDateTime;

@Entity
@Table(name = "image_records")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ImageRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "image_id", nullable = false, unique = true)
    private String imageId;

    @Column(name = "original_filename", nullable = false)
    private String originalFilename;

    @Column(name = "stored_filename")
    private String storedFilename;

    @Column(name = "format")
    private String format;

    @Column(name = "width")
    private Integer width;

    @Column(name = "height")
    private Integer height;

    @Column(name = "file_size")
    private Long fileSize;

    @Column(name = "processing_status", nullable = false)
    @Enumerated(EnumType.STRING)
    private ProcessingStatus processingStatus;

    @Column(name = "processed_filename")
    private String processedFilename;

    @Column(name = "contrast_clip")
    private Double contrastClip;

    @Column(name = "bg_morph_size")
    private Integer bgMorphSize;

    @Column(name = "book_name")
    private String bookName;

    @Column(name = "volume_number")
    private String volumeNumber;

    @Column(name = "page_number")
    private Integer pageNumber;

    @Column(name = "description", length = 2000)
    private String description;

    @Column(name = "uploaded_at", nullable = false)
    private LocalDateTime uploadedAt;

    @Column(name = "processed_at")
    private LocalDateTime processedAt;

    @PrePersist
    protected void onCreate() {
        uploadedAt = LocalDateTime.now();
        if (processingStatus == null) {
            processingStatus = ProcessingStatus.UPLOADED;
        }
    }
}
