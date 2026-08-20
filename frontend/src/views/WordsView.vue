<script setup>
import { computed, ref, watch } from 'vue'
import { addWord, deleteWord, enrichWords, listWords } from '../api.js'

const PAGE_SIZE = 20
const words = ref([])
const wordInput = ref('')
const searchInput = ref('')
const sortBy = ref('created')
const page = ref(1)
const saving = ref(false)
const querying = ref(false)
const msg = ref('')
const err = ref('')
const pending = computed(() => words.value.filter((word) => !word.enriched).length)
const filteredWords = computed(() => {
  const query = searchInput.value.trim().toLowerCase()
  const items = query ? words.value.filter((item) =>
    item.word.toLowerCase().includes(query) ||
    (item.meaning || '').toLowerCase().includes(query)
  ) : [...words.value]

  if (sortBy.value === 'frequency') {
    const rank = { 高: 3, 中: 2, 低: 1 }
    return items.sort((a, b) => (rank[b.frequency] || 0) - (rank[a.frequency] || 0) || b.id - a.id)
  }
  if (sortBy.value === 'wrong') {
    return items.sort((a, b) => Number(b.wrong || 0) - Number(a.wrong || 0) || b.id - a.id)
  }
  return items.sort((a, b) => b.id - a.id)
})
const pageCount = computed(() => Math.max(1, Math.ceil(filteredWords.value.length / PAGE_SIZE)))
const pagedWords = computed(() => {
  const start = (page.value - 1) * PAGE_SIZE
  return filteredWords.value.slice(start, start + PAGE_SIZE)
})

watch([searchInput, sortBy], () => (page.value = 1))
watch(pageCount, (count) => {
  if (page.value > count) page.value = count
})

async function load() {
  try {
    words.value = (await listWords()) || []
  } catch (e) {
    err.value = e.message || '加载失败'
  }
}

async function save() {
  const word = wordInput.value.trim()
  if (!word) return
  saving.value = true
  msg.value = ''
  err.value = ''
  try {
    await addWord(word)
    wordInput.value = ''
    msg.value = '已保存，点击开始查询可批量补全'
    await load()
  } catch (e) {
    err.value = e.message || '保存失败'
  } finally {
    saving.value = false
  }
}

async function query() {
  querying.value = true
  msg.value = ''
  err.value = ''
  try {
    const result = await enrichWords()
    msg.value = result.total ? `成功查询${result.updated}/${result.total}个` : '没有待查询单词'
    await load()
  } catch (e) {
    err.value = e.message || '查询失败'
  } finally {
    querying.value = false
  }
}

async function remove(id) {
  await deleteWord(id)
  await load()
}

load()
</script>

<template>
  <section class="panel">
    <p class="eyebrow">WORD BANK</p>
    <h1>积少成多</h1>
    <form class="row add-row" @submit.prevent="save">
      <input v-model="wordInput" class="field" placeholder="输入英文单词" autocomplete="off" />
      <button class="primary" :disabled="saving">保存</button>
    </form>
    <button class="query" :disabled="querying || !pending" @click="query">
      {{ querying ? '查询中…' : `开始查询${pending ? ` · ${pending}` : ''}` }}
    </button>
    <p v-if="msg" class="msg">{{ msg }}</p>
    <p v-if="err" class="msg err">{{ err }}</p>
  </section>

  <div v-if="words.length" class="list-tools">
    <div class="search-box">
      <input
        v-model="searchInput"
        class="field"
        type="search"
        placeholder="搜索单词或释义"
        autocomplete="off"
      />
      <span v-if="searchInput" class="search-count">{{ filteredWords.length }} 个结果</span>
    </div>
    <select v-model="sortBy" class="sort-select" aria-label="词库排序">
      <option value="created">加入时间</option>
      <option value="frequency">考频率</option>
      <option value="wrong">错误次数</option>
    </select>
  </div>

  <ul class="list">
    <li v-for="item in pagedWords" :key="item.id">
      <RouterLink class="word-link" :to="`/words/${item.id}`">
        <span class="word">{{ item.word }}</span>
        <span class="meta">{{ item.meaning || '等待查询' }}</span>
      </RouterLink>
      <span v-if="item.frequency" class="tag" :class="`freq-${item.frequency}`">{{ item.frequency }}频</span>
      <button class="delete" @click="remove(item.id)">删除</button>
    </li>
  </ul>
  <nav v-if="filteredWords.length > PAGE_SIZE" class="pagination" aria-label="词库分页">
    <button :disabled="page === 1" @click="page -= 1">上一页</button>
    <span>第 {{ page }} / {{ pageCount }} 页</span>
    <button :disabled="page === pageCount" @click="page += 1">下一页</button>
  </nav>
  <p v-if="!words.length" class="empty">词库还是空的，先存一个新词。</p>
  <p v-else-if="!filteredWords.length" class="empty">没有找到“{{ searchInput.trim() }}”</p>
</template>
