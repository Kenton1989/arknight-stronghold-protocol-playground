import { createRouter, createWebHistory } from 'vue-router'
import OperatorListView from './views/OperatorListView.vue'

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/operator-list' },
    { path: '/operator-list', component: OperatorListView },
    { path: '/:pathMatch(.*)*', redirect: '/operator-list' },
  ],
})
