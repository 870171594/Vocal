async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (res.status === 204 || res.status === 404) return null
  const text = await res.text()
  const data = text ? JSON.parse(text) : null
  if (!res.ok) {
    const msg = (data && (data.detail || data.message)) || res.statusText
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg))
  }
  return data
}

export function listWords() {
  return request('/api/words')
}

export function getWord(id) {
  return request(`/api/words/${id}`)
}

export function enrichWords() {
  return request('/api/words/enrich', { method: 'POST' })
}

export function addWord(word) {
  return request('/api/words', {
    method: 'POST',
    body: JSON.stringify({ word }),
  })
}

export function patchWord(id, body) {
  return request(`/api/words/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(body),
  })
}

export function reviewWord(id, result) {
  return request(`/api/words/${id}/review`, {
    method: 'POST',
    body: JSON.stringify({ result }),
  })
}

export function deleteWord(id) {
  return request(`/api/words/${id}`, { method: 'DELETE' })
}

export function randomWord() {
  return request('/api/words/random')
}
