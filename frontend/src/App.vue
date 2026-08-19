<template>
  <header>
    <RouterLink class="brand" to="/">轻量背词</RouterLink>
    <nav class="tabs">
      <RouterLink to="/">词库</RouterLink>
      <RouterLink to="/review">复查</RouterLink>
    </nav>
  </header>
  <main><RouterView /></main>
</template>
