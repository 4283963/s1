import { defineStore } from 'pinia'
import { imageApi } from '@/api'

export const useImageStore = defineStore('image', {
  state: () => ({
    images: [],
    loading: false,
    currentImage: null,
    tilesMeta: null
  }),

  actions: {
    async fetchImages() {
      this.loading = true
      try {
        const { data } = await imageApi.list()
        this.images = data
      } finally {
        this.loading = false
      }
    },

    async fetchImage(imageId) {
      const { data } = await imageApi.get(imageId)
      this.currentImage = data
      return data
    },

    async fetchTilesMeta(imageId) {
      const { data } = await imageApi.getTilesMeta(imageId)
      this.tilesMeta = data
      return data
    },

    async uploadImage(file, metadata) {
      const { data } = await imageApi.upload(file, metadata)
      this.images.push(data)
      return data
    },

    async processImage(imageId, params) {
      const { data } = await imageApi.process(imageId, params)
      const idx = this.images.findIndex(img => img.imageId === imageId)
      if (idx !== -1) {
        this.images[idx].processingStatus = 'PROCESSED'
        this.images[idx].processedFilename = data.processedFile
      }
      return data
    },

    async deleteImage(imageId) {
      await imageApi.remove(imageId)
      this.images = this.images.filter(img => img.imageId !== imageId)
    }
  }
})
