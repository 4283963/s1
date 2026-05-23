import axios from 'axios'

const javaApi = axios.create({
  baseURL: '/api-java',
  timeout: 60000
})

const pythonApi = axios.create({
  baseURL: '/api-py',
  timeout: 120000
})

javaApi.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('Java API Error:', error.message)
    return Promise.reject(error)
  }
)

pythonApi.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('Python API Error:', error.message)
    return Promise.reject(error)
  }
)

export const imageApi = {
  upload(file, metadata = {}) {
    const formData = new FormData()
    formData.append('file', file)
    if (metadata.bookName) formData.append('bookName', metadata.bookName)
    if (metadata.volumeNumber) formData.append('volumeNumber', metadata.volumeNumber)
    if (metadata.pageNumber) formData.append('pageNumber', metadata.pageNumber)
    if (metadata.description) formData.append('description', metadata.description)
    return javaApi.post('/images/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  process(imageId, params = {}) {
    return javaApi.post(`/images/${imageId}/process`, params)
  },

  list() {
    return javaApi.get('/images')
  },

  get(imageId) {
    return javaApi.get(`/images/${imageId}`)
  },

  updateMetadata(imageId, metadata) {
    return javaApi.patch(`/images/${imageId}/metadata`, metadata)
  },

  remove(imageId) {
    return javaApi.delete(`/images/${imageId}`)
  },

  getTilesMeta(imageId) {
    return pythonApi.get(`/image/tiles-meta/${imageId}`)
  },

  getTile(imageId, level, row, col, original = false) {
    return pythonApi.get(
      `/image/tile/${imageId}/${level}/${row}/${col}?original=${original}`,
      { responseType: 'blob' }
    )
  },

  downloadProcessed(imageId) {
    return pythonApi.get(`/image/download/${imageId}`, {
      responseType: 'blob'
    })
  },

  extractSeal(imageId, params = {}) {
    return pythonApi.post(`/image/extract-seal/${imageId}`, params)
  },

  downloadSeal(filename) {
    return pythonApi.get(`/image/download-seal/${filename}`, {
      responseType: 'blob'
    })
  },

  listSeals(imageId) {
    return pythonApi.get(`/image/seals/${imageId}`)
  }
}
