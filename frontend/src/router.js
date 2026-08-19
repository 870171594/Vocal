import { createRouter, createWebHistory } from 'vue-router'
import WordsView from './views/WordsView.vue'
import ReviewView from './views/ReviewView.vue'
import WordView from './views/WordView.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: WordsView },
    { path: '/review', component: ReviewView },
    { path: '/words/:id', component: WordView },
  ],
})
