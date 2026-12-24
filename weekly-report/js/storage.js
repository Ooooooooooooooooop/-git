/**
 * 周报管理系统 - 数据层 + 后端API预留层
 * 
 * 当前使用 localStorage 做前端自闭环存储。
 * 后续连接阿里云服务器时，只需将 API 对象中的函数体替换为 fetch 调用，
 * 组件层无需任何修改。
 * 
 * 后端接口约定（预留）：
 *   GET    /api/{resource}          -> 列表
 *   POST   /api/{resource}          -> 新增
 *   PUT    /api/{resource}/{id}     -> 更新
 *   DELETE /api/{resource}/{id}     -> 删除
 */

// ========== localStorage 工具 ==========
const Store = {
  get(key, def) {
    try {
      const v = localStorage.getItem(key);
      return v ? JSON.parse(v) : def;
    } catch (e) { return def; }
  },
  set(key, val) {
    localStorage.setItem(key, JSON.stringify(val));
  },
  remove(key) {
    localStorage.removeItem(key);
  },
  genId() {
    return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  }
};

// ========== 数据集合键名 ==========
const KEYS = {
  PLANS: 'plans',
  REQUIREMENTS: 'requirements',
  DAILY_WORKS: 'dailyWorks',
  TEMPLATES: 'templates',
  WEEKLY_REPORTS: 'weeklyReports',
  CUSTOMERS: 'customers',
  PURCHASES: 'purchases',
  SETTINGS: 'settings'
};

// ========== 通用CRUD工厂 ==========
function createCRUD(key) {
  return {
    list() {
      return Promise.resolve(Store.get(key, []));
    },
    create(item) {
      const list = Store.get(key, []);
      item.id = item.id || Store.genId();
      item.createdAt = new Date().toISOString();
      list.push(item);
      Store.set(key, list);
      return Promise.resolve(item);
    },
    update(id, patch) {
      const list = Store.get(key, []);
      const idx = list.findIndex(i => i.id === id);
      if (idx > -1) {
        list[idx] = { ...list[idx], ...patch, updatedAt: new Date().toISOString() };
        Store.set(key, list);
        return Promise.resolve(list[idx]);
      }
      return Promise.reject(new Error('not found'));
    },
    remove(id) {
      const list = Store.get(key, []);
      const filtered = list.filter(i => i.id !== id);
      Store.set(key, filtered);
      return Promise.resolve(true);
    },
    batchRemove(ids) {
      const list = Store.get(key, []);
      const filtered = list.filter(i => !ids.includes(i.id));
      Store.set(key, filtered);
      return Promise.resolve(true);
    }
  };
}

// ========== 各业务数据API ==========
// 后续替换为后端时，把每个函数体改成 fetch 调用即可
const API = {
  // ---- 计划管理 ----
  plans: createCRUD(KEYS.PLANS),

  // ---- 需求管理 ----
  requirements: createCRUD(KEYS.REQUIREMENTS),

  // ---- 每日工作 ----
  dailyWorks: createCRUD(KEYS.DAILY_WORKS),

  // ---- 模板中心 ----
  templates: {
    ...createCRUD(KEYS.TEMPLATES),
    // 初始化默认模板
    initDefault() {
      const list = Store.get(KEYS.TEMPLATES, []);
      if (list.length === 0) {
        const defaultTpl = {
          id: 'default',
          name: '标准周报',
          isDefault: true,
          sections: [
            { title: '本周完成', source: 'completed_plans' },
            { title: '进行中', source: 'in_progress_plans' },
            { title: '下周计划', source: 'free_text' },
            { title: '风险与问题', source: 'free_text' }
          ],
          createdAt: new Date().toISOString()
        };
        Store.set(KEYS.TEMPLATES, [defaultTpl]);
        return defaultTpl;
      }
      return list[0];
    }
  },

  // ---- 周报历史 ----
  weeklyReports: createCRUD(KEYS.WEEKLY_REPORTS),

  // ---- 项目进展跟踪（客户/样品） ----
  customers: createCRUD(KEYS.CUSTOMERS),

  // ---- 采购订单 ----
  purchases: {
    ...createCRUD(KEYS.PURCHASES),
    // 生成采购单号：CG + 年月日 + 三位序号
    genOrderNo() {
      const list = Store.get(KEYS.PURCHASES, []);
      const today = new Date();
      const dateStr = today.getFullYear().toString() +
        (today.getMonth() + 1).toString().padStart(2, '0') +
        today.getDate().toString().padStart(2, '0');
      const todayOrders = list.filter(o => o.orderNo && o.orderNo.includes('CG' + dateStr));
      const seq = (todayOrders.length + 1).toString().padStart(3, '0');
      return 'CG' + dateStr + seq;
    }
  },

  // ---- 个人设置 ----
  settings: {
    get() {
      return Promise.resolve(Store.get(KEYS.SETTINGS, {
        userName: '管理员',
        companyName: '科技有限公司'
      }));
    },
    save(data) {
      Store.set(KEYS.SETTINGS, data);
      return Promise.resolve(data);
    }
  },

  // ---- 仪表盘统计 ----
  dashboard: {
    async stats() {
      const [plans, reqs, customers] = await Promise.all([
        API.plans.list(),
        API.requirements.list(),
        API.customers.list()
      ]);
      const completed = plans.filter(p => p.status === '已完成').length;
      const inProgress = plans.filter(p => p.status === '进行中').length;
      const today = new Date().toISOString().slice(0, 10);
      const delayed = plans.filter(p => p.status !== '已完成' && p.endDate < today).length;
      const deliveredReqs = reqs.filter(r => r.status === '已交付').length;
      // 成交客户数：报告发放情况为"已发放"的视为成交
      const closedCustomers = customers.filter(c => c.reportStatus === '已发放').length;
      return {
        totalPlans: plans.length,
        completed,
        inProgress,
        delayed,
        deliveredReqs,
        totalCustomers: customers.length,
        closedCustomers
      };
    }
  }
};

// 初始化默认模板
API.templates.initDefault();

// ========== 粒子背景动画 ==========
function initParticles() {
  const canvas = document.getElementById('particleCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  let particles = [];
  const PARTICLE_COUNT = 40;

  function resize() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }
  resize();
  window.addEventListener('resize', resize);

  for (let i = 0; i < PARTICLE_COUNT; i++) {
    particles.push({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      size: Math.random() * 2 + 1,
      speedY: -(Math.random() * 0.5 + 0.2),
      speedX: (Math.random() - 0.5) * 0.3,
      opacity: Math.random() * 0.6 + 0.2,
      flickerSpeed: Math.random() * 0.02 + 0.005
    });
  }

  function animate() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    particles.forEach(p => {
      p.y += p.speedY;
      p.x += p.speedX;
      p.opacity += p.flickerSpeed;
      if (p.opacity > 0.8 || p.opacity < 0.15) p.flickerSpeed *= -1;
      if (p.y < -10) { p.y = canvas.height + 10; p.x = Math.random() * canvas.width; }
      if (p.x < -10) p.x = canvas.width + 10;
      if (p.x > canvas.width + 10) p.x = -10;

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(255, 180, 80, ${p.opacity})`;
      ctx.fill();
      ctx.shadowBlur = 8;
      ctx.shadowColor = 'rgba(255, 150, 50, 0.6)';
    });
    ctx.shadowBlur = 0;
    requestAnimationFrame(animate);
  }
  animate();
}

// 页面加载完成后启动粒子
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initParticles);
} else {
  initParticles();
}
