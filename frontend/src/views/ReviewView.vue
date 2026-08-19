<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { listWords, patchWord } from '../api.js'

const mode = ref('spell')
const card = ref(null)
const letters = ref([])
const hinted = ref(false)
const revealed = ref(false)
const correct = ref(false)
const loading = ref(false)
const msg = ref('选择一种方式开始复查')
const queue = ref([])
const position = ref(0)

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
    queue.value = shuffle(((await listWords()) || []).filter((word) => word.enriched))
    position.value = 0
    if (!queue.value.length) {
      card.value = null
      msg.value = '没有已查询的单词'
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

async function next() {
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

function input(i, event) {
  if (revealed.value) return
  letters.value[i] = event.target.value.replace(/[^a-z]/gi, '').slice(-1).toLowerCase()
  event.target.value = letters.value[i]
  if (letters.value[i]) event.target.nextElementSibling?.focus()

  if (letters.value.every(Boolean) && letters.value.join('').toLowerCase() === card.value.word.toLowerCase()) {
    correct.value = true
    revealed.value = true
    msg.value = '回答正确'
  }
}

function backspace(i, event) {
  if (event.key === 'Backspace' && !letters.value[i] && i > 0) {
    event.target.previousElementSibling?.focus()
  }
}

function paste(event) {
  event.preventDefault()
  const text = event.clipboardData.getData('text').replace(/[^a-z]/gi, '').toLowerCase()
  if (!text) return
  letters.value = Array.from(card.value.word, (_, i) => text[i] || '')
  if (letters.value.join('').toLowerCase() === card.value.word.toLowerCase()) {
    correct.value = true
    revealed.value = true
    msg.value = '回答正确'
  } else {
    nextTick(() => document.querySelectorAll('.cell')[Math.min(text.length, letters.value.length - 1)]?.focus())
  }
}

function hint() {
  hinted.value = true
  if (mode.value === 'spell') {
    letters.value[0] = card.value.word[0].toLowerCase()
    msg.value = `首字母是 ${card.value.word[0].toUpperCase()}`
  } else {
    msg.value = card.value.example || '这个单词暂无例句'
  }
}

function know() {
  hinted.value = false
  revealed.value = true
  msg.value = '看看完整信息，再进入下一个'
}

async function forget() {
  if (!revealed.value) {
    try {
      await patchWord(card.value.id, { wrong: 1 })
      card.value.wrong = Number(card.value.wrong || 0) + 1
    } catch {
      msg.value = '错误次数记录失败，但仍可继续复查'
    }
  }
  hinted.value = false
  revealed.value = true
  correct.value = false
  letters.value = Array.from(card.value.word)
  if (!msg.value.includes('失败')) msg.value = '已记为忘记'
}

function onKeydown(event) {
  if (event.key === 'Enter' && card.value && revealed.value && !loading.value) {
    event.preventDefault()
    next()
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

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div class="review-modes">
    <button :class="{ active: mode === 'spell' }" @click="changeMode('spell')">看中文写英文</button>
    <button :class="{ active: mode === 'card' }" @click="changeMode('card')">单词卡片</button>
  </div>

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
          @keydown="backspace(i, $event)"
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
        <button @click="hint">提示{{ mode === 'card' ? ' · Space' : '' }}</button>
        <button v-if="mode === 'card'" class="primary" @click="know">会 · 1</button>
        <button class="forget" @click="forget">忘记了{{ mode === 'card' ? ' · 2' : '' }}</button>
      </div>
      <button v-else class="next-button primary" @click="next">下一个 · Enter</button>
    </template>

    <template v-else>
      <h1>准备好了吗？</h1>
      <p class="msg review-message">{{ msg }}</p>
      <button class="next-button primary" :disabled="loading" @click="start">{{ loading ? '加载中…' : (queue.length ? '再来一轮' : '开始复查') }}</button>
    </template>
  </section>
</template>
