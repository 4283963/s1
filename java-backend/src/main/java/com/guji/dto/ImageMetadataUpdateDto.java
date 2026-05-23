package com.guji.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class ImageMetadataUpdateDto {

    @Size(max = 200)
    private String bookName;

    @Size(max = 50)
    private String volumeNumber;

    private Integer pageNumber;

    @Size(max = 2000)
    private String description;
}
