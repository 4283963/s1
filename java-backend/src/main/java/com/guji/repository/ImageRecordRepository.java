package com.guji.repository;

import com.guji.entity.ImageRecord;
import com.guji.entity.ProcessingStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface ImageRecordRepository extends JpaRepository<ImageRecord, Long> {

    Optional<ImageRecord> findByImageId(String imageId);

    List<ImageRecord> findByProcessingStatus(ProcessingStatus status);

    List<ImageRecord> findByBookNameContainingIgnoreCase(String bookName);

    void deleteByImageId(String imageId);

    boolean existsByImageId(String imageId);
}
