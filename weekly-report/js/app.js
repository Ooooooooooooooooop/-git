/**
 * 周报管理系统 - 应用入口
 * Vue3 + Vue Router(哈希模式) + Element Plus
 */

const { createApp, ref, onMounted, computed } = Vue;
const { createRouter, createWebHashHistory } = VueRouter;

// ========== 路由配置 ==========
const routes = [
  { path: '/', component: window.Dashboard, meta: { title: '仪表盘' } },
  { path: '/plan', component: window.PlanList, meta: { title: '计划管理' } },
  { path: '/requirement', component: window.RequirementList, meta: { title: '需求管理' } },
  { path: '/daily', component: window.DailyWork, meta: { title: '每日工作' } },
  { path: '/gantt', component: window.GanttChart, meta: { title: '甘特图' } },
  { path: '/weekly', component: window.WeeklyReport, meta: { title: '周报汇总' } },
  { path: '/template', component: window.TemplateCenter, meta: { title: '模板中心' } },
  { path: '/customer', component: window.CustomerTrack, meta: { title: '项目跟踪' } },
  { path: '/purchase', component: window.PurchaseOrder, meta: { title: '采购订单' } },
  { path: '/chat', component: window.ChatPage, meta: { title: '消息' } },
  { path: '/settings', component: window.SettingsPage, meta: { title: '个人设置' } },
  { path: '/:pathMatch(.*)*', redirect: '/' }
];

const router = createRouter({
  history: createWebHashHistory(),
  routes
});

// ========== 根应用 ==========
const app = createApp({
  setup() {
    const companyName = ref('科技有限公司');
    const userName = ref('管理员');
    const activeMenu = computed(() => router.currentRoute.value.path);

    async function loadSettings() {
      const s = await API.settings.get();
      companyName.value = s.companyName || '科技有限公司';
      userName.value = s.userName || '管理员';
    }

    // 监听设置更新事件
    window.addEventListener('settings-updated', (e) => {
      if (e.detail) {
        companyName.value = e.detail.companyName || companyName.value;
        userName.value = e.detail.userName || userName.value;
      }
    });

    onMounted(loadSettings);

    return { companyName, userName, activeMenu };
  }
});

// 注册 Element Plus
app.use(ElementPlus);
// 注册路由
app.use(router);

// 挂载
app.mount('#app');

console.log('%c周报管理系统已启动', 'color:#ff6b35;font-size:16px;font-weight:bold');
console.log('%c技术栈: Vue3 + Vue Router + Element Plus (CDN)', 'color:#8b92a5');
console.log('%c数据存储: localStorage (前端自闭环)', 'color:#8b92a5');
console.log('%c后续连接后端: 修改 js/storage.js 中 API 对象的函数体为 fetch 调用即可', 'color:#ffd700');
