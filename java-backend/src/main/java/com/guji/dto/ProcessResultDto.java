package com.guji.dto;

import lombok.Data;
import lombok.Builder;
import lombok.AllArgsConstructor;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ProcessResultDto {
    private String imageId;
    private String processedFile;
    private Integer width;
    private Integer height;
    private Integer tileSize;
    private Integer cols;
    private Integer rows;
}
