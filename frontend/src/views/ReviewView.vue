<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { listWords, reviewWord } from '../api.js'

const mode = ref('spell')
const dateFilter = ref('today')
const reviewWords = ref([])
const card = ref(null)
const letters = ref([])
const hinted = ref(false)
const revealed = ref(false)
const correct = ref(false)
const loading = ref(false)
const recording = ref(false)
const reviewed = ref(false)
const reviewResult = ref('')
const msg = ref('选择一种方式开始复查')
const queue = ref([])
const position = ref(0)
const dueCount = computed(() => reviewWords.value.filter(isDue).length)
const dateOptions = computed(() => {
  const counts = new Map()
  for (const word of reviewWords.value) {
    const date = createdDate(word)
    if (date) counts.set(date, (counts.get(date) || 0) + 1)
  }
  return [...counts.entries()]
    .sort(([a], [b]) => b.localeCompare(a))
    .map(([date, count]) => ({ date, count }))
})

function createdDate(word) {
  const timestamp = word.created_at
  if (!timestamp) return ''
  const date = new Date(`${timestamp.replace(' ', 'T')}Z`)
  if (Number.isNaN(date.getTime())) return timestamp.slice(0, 10)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function parseTimestamp(timestamp) {
  if (!timestamp) return null
  const date = new Date(`${timestamp.replace(' ', 'T')}Z`)
  return Number.isNaN(date.getTime()) ? null : date
}

function isDue(word) {
  const nextReview = parseTimestamp(word.next_review_at)
  if (!nextReview) return true
  nextReview.setHours(0, 0, 0, 0)
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return nextReview <= today
}

function dateLabel(date) {
  const [year, month, day] = date.split('-')
  return `${year}年${month}月${day}日`
}

function shuffle(items) {
  for (let i = items.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[items[i], items[j]] = [items[j], items[i]]
  }
  return items
}

async function start() {
  loading.value = true
  try {
    reviewWords.value = ((await listWords()) || []).filter((word) => word.enriched)
    let selected = reviewWords.value
    if (dateFilter.value === 'today') selected = selected.filter(isDue)
    else if (dateFilter.value !== 'all') selected = selected.filter((word) => createdDate(word) === dateFilter.value)
    queue.value = shuffle([...selected])
    position.value = 0
    if (!queue.value.length) {
      card.value = null
      msg.value = dateFilter.value === 'today' ? '今天没有待复习的单词' : '这个范围没有已查询的单词'
      return
    }
    await showCard()
  } catch {
    card.value = null
    msg.value = '词库加载失败'
  } finally {
    loading.value = false
  }
}

function changeDate() {
  card.value = null
  queue.value = []
  position.value = 0
  msg.value = '点击开始复查'
}

async function next() {
  if (reviewResult.value && !reviewed.value && !(await recordReview(reviewResult.value))) return
  position.value += 1
  if (position.value >= queue.value.length) {
    card.value = null
    msg.value = `本轮完成，共复查 ${queue.value.length} 个单词`
    return
  }
  await showCard()
}

async function showCard() {
    card.value = queue.value[position.value]
    const word = card.value
    letters.value = Array.from(word.word, () => '')
    hinted.value = false
    revealed.value = false
    correct.value = false
    reviewed.value = false
    reviewResult.value = ''
    msg.value = ''
    if (mode.value === 'spell') {
      await nextTick()
      document.querySelector('.cell')?.focus()
    }
}

function changeMode(value) {
  mode.value = value
  card.value = null
  queue.value = []
  position.value = 0
  msg.value = '点击开始复查'
}

async function input(i, event) {
  if (revealed.value) return
  letters.value[i] = event.target.value.replace(/[^a-z]/gi, '').slice(-1).toLowerCase()
  event.target.value = letters.value[i]
  if (letters.value[i]) event.target.nextElementSibling?.focus()

  if (letters.value.every(Boolean) && letters.value.join('').toLowerCase() === card.value.word.toLowerCase()) {
    correct.value = true
    revealed.value = true
    msg.value = '回答正确'
    await recordReview(hinted.value ? 'hinted' : 'correct')
  }
}

function focusCell(index) {
  nextTick(() => document.querySelectorAll('.cell')[index]?.focus())
}

function cellKeydown(i, event) {
  if (event.key === 'ArrowLeft' && i > 0) {
    event.preventDefault()
    focusCell(i - 1)
  } else if (event.key === 'ArrowRight' && i < letters.value.length - 1) {
    event.preventDefault()
    focusCell(i + 1)
  } else if (event.key === 'Backspace') {
    event.preventDefault()
    if (letters.value[i]) {
      letters.value[i] = ''
      event.target.value = ''
    } else if (i > 0) {
      letters.value[i - 1] = ''
      focusCell(i - 1)
    }
  }
}

async function paste(event) {
  event.preventDefault()
  const text = event.clipboardData.getData('text').replace(/[^a-z]/gi, '').toLowerCase()
  if (!text) return
  letters.value = Array.from(card.value.word, (_, i) => text[i] || '')
  if (letters.value.join('').toLowerCase() === card.value.word.toLowerCase()) {
    correct.value = true
    revealed.value = true
    msg.value = '回答正确'
    await recordReview(hinted.value ? 'hinted' : 'correct')
  } else {
    nextTick(() => document.querySelectorAll('.cell')[Math.min(text.length, letters.value.length - 1)]?.focus())
  }
}

function hint() {
  hinted.value = true
  if (mode.value === 'spell') {
    letters.value[0] = card.value.word[0].toLowerCase()
    msg.value = `首字母是 ${card.value.word[0].toUpperCase()}`
    focusCell(Math.min(1, letters.value.length - 1))
  } else {
    msg.value = card.value.example || '这个单词暂无例句'
  }
}

function clearAnswer() {
  letters.value = Array.from(card.value.word, (_, i) => (hinted.value && i === 0 ? card.value.word[0].toLowerCase() : ''))
  correct.value = false
  msg.value = hinted.value ? `首字母是 ${card.value.word[0].toUpperCase()}` : '已清空答案'
  focusCell(hinted.value && letters.value.length > 1 ? 1 : 0)
}

async function recordReview(result) {
  reviewResult.value = result
  if (reviewed.value || recording.value) return reviewed.value
  recording.value = true
  try {
    const updated = await reviewWord(card.value.id, result)
    Object.assign(card.value, updated)
    reviewed.value = true
    return true
  } catch {
    msg.value = '复习进度记录失败，进入下一个时将重试'
    return false
  } finally {
    recording.value = false
  }
}

async function know() {
  const result = hinted.value ? 'hinted' : 'correct'
  revealed.value = true
  msg.value = '看看完整信息，再进入下一个'
  await recordReview(result)
}

async function forget() {
  hinted.value = false
  revealed.value = true
  correct.value = false
  letters.value = Array.from(card.value.word)
  msg.value = '已记为忘记'
  await recordReview('forgot')
}

function onKeydown(event) {
  if (event.key === 'Enter' && card.value && !loading.value && !recording.value) {
    event.preventDefault()
    if (revealed.value) next()
    else forget()
    return
  }
  if (mode.value === 'spell' && card.value && !revealed.value) {
    if (event.code === 'Space') {
      event.preventDefault()
      hint()
    } else if (event.key === 'Escape') {
      event.preventDefault()
      clearAnswer()
    }
    return
  }
  if (mode.value === 'card' && card.value && !revealed.value) {
    if (event.code === 'Space') {
      event.preventDefault()
      hint()
    } else if (event.key === '1') {
      event.preventDefault()
      know()
    } else if (event.key === '2') {
      event.preventDefault()
      forget()
    }
  }
}

onMounted(async () => {
  window.addEventListener('keydown', onKeydown)
  try {
    reviewWords.value = ((await listWords()) || []).filter((word) => word.enriched)
  } catch {
    msg.value = '词库加载失败'
  }
})
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div class="review-modes">
    <button :class="{ active: mode === 'spell' }" @click="changeMode('spell')">看中文写英文</button>
    <button :class="{ active: mode === 'card' }" @click="changeMode('card')">单词卡片</button>
  </div>
  <label class="review-filter">
    <span>复查范围</span>
    <select v-model="dateFilter" class="sort-select" @change="changeDate">
      <option value="today">今日待复习（{{ dueCount }} 个）</option>
      <option value="all">全部已查询（{{ reviewWords.length }} 个）</option>
      <option v-for="option in dateOptions" :key="option.date" :value="option.date">
        {{ dateLabel(option.date) }}（{{ option.count }} 个）
      </option>
    </select>
  </label>

  <section class="review panel">
    <p class="eyebrow">QUICK REVIEW</p>
    <template v-if="card">
      <div class="review-meta">
        <p class="review-type">{{ mode === 'spell' ? '根据中文拼写单词' : '看到单词，回想释义' }}</p>
        <span>{{ position + 1 }} / {{ queue.length }}</span>
      </div>
      <h1>{{ mode === 'spell' ? (card.meaning || '暂无释义') : card.word }}</h1>

      <div v-if="mode === 'spell'" class="grid" :class="{ correct }">
        <input
          v-for="(_, i) in letters"
          :key="i"
          class="cell"
          maxlength="1"
          :value="letters[i]"
          :disabled="revealed"
          @input="input(i, $event)"
          @keydown="cellKeydown(i, $event)"
          @paste="paste"
        />
      </div>

      <p v-if="hinted && mode === 'card' && !revealed" class="example-hint">{{ card.example || '这个单词暂无例句' }}</p>
      <p class="msg review-message" :class="{ success: correct }">{{ msg }}</p>

      <div v-if="revealed" class="review-detail">
        <div class="detail-title compact">
          <strong>{{ card.word }}</strong>
          <span v-if="card.frequency" class="tag" :class="`freq-${card.frequency}`">{{ card.frequency }}频</span>
        </div>
        <div class="tags">
          <span v-for="pos in (card.pos || '').split(';').filter(Boolean)" :key="pos" class="tag pos">{{ pos.trim() }}</span>
          <span v-if="!card.pos" class="tag muted">待查询</span>
        </div>
        <p class="review-meaning">{{ card.meaning || '暂无释义' }}</p>
        <p class="review-example">{{ card.example || '暂无例句' }}</p>
        <p class="review-wrong">错误次数 {{ card.wrong || 0 }}</p>
      </div>

      <div v-if="!revealed" class="row review-actions">
        <button @click="hint">提示 · Space</button>
        <button v-if="mode === 'card'" class="primary" @click="know">会 · 1</button>
        <button class="forget" :disabled="recording" @click="forget">忘记了 · Enter</button>
      </div>
      <button v-else class="next-button primary" :disabled="recording" @click="next">
        {{ recording ? '记录中…' : '下一个 · Enter' }}
      </button>
    </template>

    <template v-else>
      <h1>准备好了吗？</h1>
      <p class="msg review-message">{{ msg }}</p>
      <button class="next-button primary" :disabled="loading" @click="start">{{ loading ? '加载中…' : (queue.length ? '再来一轮' : '开始复查') }}</button>
    </template>
  </section>
</template>
