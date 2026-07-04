import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAppStore = defineStore('app', () => {
  // State
  const sidebarCollapsed = ref(false)
  const breadcrumbs = ref([])
  const pageTitle = ref('')
  const loading = ref(false)

  // Getters
  const sidebarWidth = computed(() =>
    sidebarCollapsed.value ? '64px' : '220px'
  )

  // Actions

  /**
   * Toggle sidebar collapsed state
   */
  const toggleSidebar = () => {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  /**
   * Set sidebar collapsed state explicitly
   * @param {boolean} collapsed
   */
  const setSidebarCollapsed = (collapsed) => {
    sidebarCollapsed.value = collapsed
  }

  /**
   * Set breadcrumbs
   * @param {Array} items - [{ title, path }]
   */
  const setBreadcrumbs = (items) => {
    breadcrumbs.value = items
  }

  /**
   * Set page title
   * @param {string} title
   */
  const setPageTitle = (title) => {
    pageTitle.value = title
  }

  /**
   * Set global loading state
   * @param {boolean} state
   */
  const setLoading = (state) => {
    loading.value = state
  }

  return {
    // State
    sidebarCollapsed,
    breadcrumbs,
    pageTitle,
    loading,
    // Getters
    sidebarWidth,
    // Actions
    toggleSidebar,
    setSidebarCollapsed,
    setBreadcrumbs,
    setPageTitle,
    setLoading,
  }
})
