<script setup>
const emit = defineEmits(['letter', 'backspace', 'hint', 'clear', 'forget'])

const rows = [
  ['q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p'],
  ['a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l'],
  ['z', 'x', 'c', 'v', 'b', 'n', 'm'],
]

function tap(letter) {
  emit('letter', letter)
}
</script>

<template>
  <div class="phone-kb" @contextmenu.prevent>
    <div v-for="(row, rowIndex) in rows" :key="rowIndex" class="kb-row" :style="{ paddingLeft: rowIndex === 1 ? '8%' : rowIndex === 2 ? '16%' : 0 }">
      <button
        v-for="letter in row"
        :key="letter"
        type="button"
        class="kb-key"
        @click="tap(letter)"
      >{{ letter }}</button>
    </div>
    <div class="kb-row kb-util">
      <button type="button" class="kb-key kb-fn" @click="emit('clear')">清空</button>
      <button type="button" class="kb-key kb-del" @click="emit('backspace')">⌫</button>
      <button type="button" class="kb-key kb-fn" @click="emit('hint')">提示</button>
      <button type="button" class="kb-key kb-forget" @click="emit('forget')">忘记</button>
    </div>
  </div>
</template>
