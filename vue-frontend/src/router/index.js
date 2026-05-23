import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'ImageList',
    component: () => import('@/views/ImageList.vue')
  },
  {
    path: '/upload',
    name: 'Upload',
    component: () => import('@/views/UploadPage.vue')
  },
  {
    path: '/compare/:imageId',
    name: 'Compare',
    component: () => import('@/views/CompareWorkbench.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
