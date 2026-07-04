import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'
import './styles/global.scss'

const app = createApp(App)
const pinia = createPinia()

// Register all Element Plus icons
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(pinia)
app.use(router)
app.use(ElementPlus, { locale: zhCn })
app.mount('#app')

// Fix: el-select dropdown not visible/positioned correctly inside dialogs.
// Popper.js teleports .el-select__popper to <body> and sets inline
// style="position: absolute; ...". CSS !important cannot override inline
// styles, so we use a MutationObserver to intercept style changes and
// force position: fixed (viewport-relative) + high z-index.
const selectPopperObserver = new MutationObserver((mutations) => {
  for (const m of mutations) {
    const el = m.target
    if (el.classList?.contains('el-select__popper')) {
      if (el.style.position !== 'fixed') el.style.position = 'fixed'
      if (el.style.zIndex !== '3000') el.style.zIndex = '3000'
    }
  }
})
selectPopperObserver.observe(document.body, {
  attributes: true,
  attributeFilter: ['style'],
  subtree: true,
})
