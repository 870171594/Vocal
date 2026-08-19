<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { getWord } from '../api.js'

const route = useRoute()
const item = ref(null)
const err = ref('')

getWord(route.params.id).then((data) => (item.value = data)).catch((e) => (err.value = e.message))
</script>

<template>
  <RouterLink class="back" to="/">← 返回词库</RouterLink>
  <p v-if="err" class="msg err">{{ err }}</p>
  <article v-else-if="item" class="detail">
    <p class="eyebrow">WORD DETAIL</p>
    <div class="detail-title">
      <h1>{{ item.word }}</h1>
      <span v-if="item.frequency" class="tag" :class="`freq-${item.frequency}`">{{ item.frequency }}频</span>
    </div>
    <div class="tags">
      <span v-for="pos in (item.pos || '').split(';').filter(Boolean)" :key="pos" class="tag pos">{{ pos.trim() }}</span>
      <span v-if="!item.pos" class="tag muted">待查询</span>
    </div>
    <section class="detail-block">
      <span>释义</span>
      <p>{{ item.meaning || '尚未生成释义' }}</p>
    </section>
    <section class="detail-block">
      <span>例句</span>
      <p class="example">{{ item.example || '尚未生成例句' }}</p>
    </section>
    <p class="wrong">答错次数 {{ item.wrong }}</p>
  </article>
</template>
