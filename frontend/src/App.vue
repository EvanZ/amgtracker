<template>
  <div class="app">
    <header>
      <div class="logo">
        <h1>Monthly Best Metal Albums</h1>
      </div>
      <nav>
        <router-link to="/">Home</router-link>
        <router-link to="/albums">Albums</router-link>
        <router-link to="/apple-music">Apple Music</router-link>
      </nav>
    </header>
    
    <main>
      <router-view />
    </main>
    
    <footer>
      <p>© {{ currentYear }} Monthly Best Metal Albums | A tracker for the best new metal releases</p>
    </footer>
  </div>
</template>

<script>
export default {
  name: 'App',
  computed: {
    currentYear() {
      return new Date().getFullYear();
    }
  }
}
</script>

<style>
/* Global styles */
:root {
  --primary-color: #1a1a1a;
  --secondary-color: #333;
  --accent-color: #c20000;
  --text-color: #f0f0f0;
  --light-text: #999;
  --border-color: #444;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Raleway', sans-serif;
  background-color: var(--primary-color);
  color: var(--text-color);
  line-height: 1.6;
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

header {
  background-color: var(--secondary-color);
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.3);
}

header .logo h1 {
  font-family: 'Cinzel', serif;
  font-weight: 700;
  font-size: 1.5rem;
  color: var(--text-color);
  text-shadow: 1px 1px 3px rgba(0, 0, 0, 0.5);
}

nav {
  display: flex;
  gap: 1.5rem;
}

nav a {
  color: var(--text-color);
  text-decoration: none;
  font-weight: 500;
  transition: color 0.3s;
  padding: 0.5rem 0;
  position: relative;
}

nav a:hover {
  color: var(--accent-color);
}

nav a.router-link-active {
  color: var(--accent-color);
}

nav a.router-link-active::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  height: 2px;
  background-color: var(--accent-color);
}

main {
  flex: 1;
  padding: 2rem;
  max-width: 1200px;
  margin: 0 auto;
  width: 100%;
}

footer {
  background-color: var(--secondary-color);
  padding: 1rem;
  text-align: center;
  font-size: 0.875rem;
  color: var(--light-text);
}

/* Responsive adjustments */
@media (max-width: 768px) {
  header {
    flex-direction: column;
    padding: 1rem;
  }
  
  header .logo {
    margin-bottom: 1rem;
  }
  
  nav {
    width: 100%;
    justify-content: space-around;
  }
  
  main {
    padding: 1rem;
  }
}
</style> 