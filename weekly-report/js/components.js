const { ref, reactive, computed, onMounted, watch } = Vue;
const { ElMessage, ElMessageBox } = ElementPlus;
function fmtDate(d){ if(!d) return ''; const dt=new Date(d); return dt.getFullYear()+'-'+(dt.getMonth()+1).toString().padStart(2,'0')+'-'+dt.getDate().toString().padStart(2,'0'); }

// 1. Dashboard
window.Dashboard = {
  template: `<div>
    <div class="stat-cards">
      <div class="stat-card" @click="$router.push('/plan')"><div class="stat-icon">&#9989;</div><div class="stat-label">已完成计划</div><div class="stat-value">{{stats.completed}}</div></div>
      <div class="stat-card" @click="$router.push('/plan')"><div class="stat-icon">&#9203;</div><div class="stat-label">进行中</div><div class="stat-value">{{stats.inProgress}}</div></div>
      <div class="stat-card" @click="$router.push('/plan')"><div class="stat-icon">&#9888;</div><div class="stat-label">延期任务</div><div class="stat-value" :style="{color:stats.delayed>0?'#ff4d4f':'#ffd700'}">{{stats.delayed}}</div></div>
      <div class="stat-card" @click="$router.push('/requirement')"><div class="stat-icon">&#127873;</div><div class="stat-label">已交付需求</div><div class="stat-value">{{stats.deliveredReqs}}</div></div>
      <div class="stat-card" @click="$router.push('/customer')"><div class="stat-icon">&#128100;</div><div class="stat-label">总客户数</div><div class="stat-value">{{stats.totalCustomers}}</div></div>
      <div class="stat-card" @click="$router.push('/customer')"><div class="stat-icon">&#129309;</div><div class="stat-label">成交客户数</div><div class="stat-value">{{stats.closedCustomers}}</div></div>
    </div>
    <div class="glass-panel"><div class="panel-title">快捷操作</div>
      <el-space wrap>
        <el-button type="primary" @click="$router.push('/daily')">&#128221; 写日报</el-button>
        <el-button type="primary" @click="$router.push('/plan')">&#128197; 新建计划</el-button>
        <el-button type="primary" @click="$router.push('/requirement')">&#128227; 新建需求</el-button>
        <el-button type="primary" @click="$router.push('/weekly')">&#9889; 生成周报</el-button>
        <el-button @click="$router.push('/customer')">&#128203; 项目跟踪</el-button>
        <el-button @click="$router.push('/purchase')">&#128722; 采购订单</el-button>
      </el-space>
    </div>
    <div class="glass-panel" v-if="delayedPlans.length>0"><div class="panel-title" style="color:#ff4d4f">&#9888; 风险预警（延期任务）</div>
      <el-table :data="delayedPlans" size="small">
        <el-table-column prop="title" label="任务名称" />
        <el-table-column prop="endDate" label="截止日期" width="120" />
        <el-table-column prop="status" label="状态" width="100"><template #default="{row}"><el-tag type="danger" size="small">{{row.status}}</el-tag></template></el-table-column>
      </el-table>
    </div></div>`,
  setup(){ const stats=reactive({completed:0,inProgress:0,delayed:0,deliveredReqs:0,totalCustomers:0,closedCustomers:0}); const delayedPlans=ref([]); async function load(){ const s=await API.dashboard.stats(); Object.assign(stats,s); const plans=await API.plans.list(); const today=fmtDate(new Date()); delayedPlans.value=plans.filter(p=>p.status!=='已完成'&&p.endDate<today);} onMounted(load); return {stats,delayedPlans}; }
};

// 2. Gantt
window.GanttChart = {
  template: `<div class="glass-panel"><div class="panel-title">项目甘特图</div>
    <div class="toolbar"><el-radio-group v-model="viewMode" size="small"><el-radio-button value="day">日视图</el-radio-button><el-radio-button value="week">周视图</el-radio-button></el-radio-group></div>
    <div v-if="plans.length===0" class="empty-state"><div class="empty-state-icon">&#128197;</div><div>暂无计划数据，请到「计划管理」添加</div></div>
    <div v-else class="gantt-container"><div class="gantt-chart" :style="{minWidth:(days.length*40+200)+'px'}">
      <div class="gantt-header"><div class="gantt-label" style="width:180px">任务</div><div style="flex:1;display:flex"><div class="gantt-header-cell" v-for="d in days" :key="d" :style="{minWidth:'40px'}">{{d.slice(5)}}</div></div></div>
      <div class="gantt-row" v-for="p in plans" :key="p.id"><div class="gantt-label" :title="p.title">{{p.title}}</div><div class="gantt-track"><div class="gantt-bar" :class="{done:p.status==='已完成',delayed:isDelayed(p)}" :style="barStyle(p)">{{p.progress||0}}%</div><div class="gantt-today" v-if="todayIdx>=0" :style="{left:(todayIdx*40)+'px'}"></div></div></div>
    </div></div></div>`,
  setup(){ const plans=ref([]); const viewMode=ref('day'); const days=ref([]); const todayIdx=ref(-1); function isDelayed(p){return p.status!=='已完成'&&p.endDate<fmtDate(new Date());} function barStyle(p){const s=days.value.indexOf(p.startDate),e=days.value.indexOf(p.endDate); if(s<0||e<0)return{display:'none'}; return{left:(s*40)+'px',width:((e-s+1)*40-4)+'px'};} async function load(){plans.value=await API.plans.list(); if(plans.value.length===0)return; const all=plans.value.flatMap(p=>[p.startDate,p.endDate]).filter(Boolean).sort(); const start=new Date(all[0]),end=new Date(all[all.length-1]); const arr=[]; for(let d=new Date(start);d<=end;d.setDate(d.getDate()+1))arr.push(fmtDate(d)); days.value=arr; todayIdx.value=arr.indexOf(fmtDate(new Date()));} onMounted(load); return {plans,viewMode,days,todayIdx,isDelayed,barStyle}; }
};

// 通用CRUD工厂（用于计划/需求等列表页）
function createListPage(opts){
  return {
    template: opts.template,
    setup(){
      const list=ref([]); const selected=ref([]); const search=ref(''); const filterStatus=ref('');
      const dialogVisible=ref(false); const editId=ref(null); const formRef=ref(null);
      const form=reactive({...opts.defaultForm});
      const filteredList=computed(()=>list.value.filter(i=>(!filterStatus.value||i.status===filterStatus.value)&&(!search.value||(i.title||'').includes(search.value))));
      async function load(){list.value=await opts.api.list();}
      function openAdd(){editId.value=null; Object.assign(form,{...opts.defaultForm}); dialogVisible.value=true;}
      function openEdit(row){editId.value=row.id; Object.assign(form,row); dialogVisible.value=true;}
      async function submit(){await formRef.value.validate(); if(editId.value){await opts.api.update(editId.value,{...form}); ElMessage.success('更新成功');}else{await opts.api.create({...form}); ElMessage.success('新增成功');} dialogVisible.value=false; load();}
      async function remove(row){await ElMessageBox.confirm('确认删除？','提示',{type:'warning'}); await opts.api.remove(row.id); ElMessage.success('删除成功'); load();}
      async function batchDelete(){await ElMessageBox.confirm('确认删除选中的 '+selected.value.length+' 条？','提示',{type:'warning'}); await opts.api.batchRemove(selected.value.map(i=>i.id)); ElMessage.success('批量删除成功'); load();}
      onMounted(load);
      return {list,selected,search,filterStatus,statuses:opts.statuses,dialogVisible,editId,form,formRef,rules:opts.rules,filteredList,openAdd,openEdit,submit,remove,batchDelete};
    }
  };
}

// 3. Plan
window.PlanList = createListPage({
  api: API.plans, statuses:['未开始','进行中','已完成','已取消'],
  defaultForm: {title:'',project:'',startDate:'',endDate:'',priority:'中',status:'未开始',progress:0,description:''},
  rules: {title:[{required:true,message:'请输入计划标题',trigger:'blur'}],startDate:[{required:true,message:'请选择开始日期',trigger:'change'}],endDate:[{required:true,message:'请选择结束日期',trigger:'change'}]},
  template: `<div class="glass-panel"><div class="panel-title">计划管理</div>
    <div class="toolbar"><el-button type="primary" @click="openAdd">+ 新增计划</el-button><el-button type="danger" :disabled="selected.length===0" @click="batchDelete">批量删除</el-button>
    <el-select v-model="filterStatus" placeholder="按状态筛选" clearable style="width:140px"><el-option v-for="s in statuses" :key="s" :label="s" :value="s" /></el-select>
    <el-input v-model="search" placeholder="搜索标题" clearable style="width:200px" /></div>
    <el-table :data="filteredList" @selection-change="v=>selected=v" stripe>
      <el-table-column type="selection" width="50"/><el-table-column type="index" label="#" width="50"/>
      <el-table-column prop="title" label="计划标题" min-width="180"/><el-table-column prop="project" label="所属项目" width="120"/>
      <el-table-column prop="startDate" label="开始日期" width="110"/><el-table-column prop="endDate" label="结束日期" width="110"/>
      <el-table-column prop="priority" label="优先级" width="80"><template #default="{row}"><el-tag :type="row.priority==='高'?'danger':row.priority==='中'?'warning':'info'" size="small">{{row.priority}}</el-tag></template></el-table-column>
      <el-table-column prop="status" label="状态" width="90"><template #default="{row}"><el-tag :type="row.status==='已完成'?'success':row.status==='进行中'?'warning':row.status==='已取消'?'info':'danger'" size="small">{{row.status}}</el-tag></template></el-table-column>
      <el-table-column prop="progress" label="进度" width="100"><template #default="{row}"><el-progress :percentage="row.progress||0" :stroke-width="8" :color="'#ff6b35'"/></template></el-table-column>
      <el-table-column label="操作" width="140" fixed="right"><template #default="{row}"><el-button size="small" type="primary" link @click="openEdit(row)">编辑</el-button><el-button size="small" type="danger" link @click="remove(row)">删除</el-button></template></el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editId?'编辑计划':'新增计划'" width="560px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="90px">
        <el-form-item label="计划标题" prop="title"><el-input v-model="form.title"/></el-form-item>
        <el-form-item label="所属项目"><el-input v-model="form.project"/></el-form-item>
        <el-form-item label="开始日期" prop="startDate"><el-date-picker v-model="form.startDate" type="date" value-format="YYYY-MM-DD" style="width:100%"/></el-form-item>
        <el-form-item label="结束日期" prop="endDate"><el-date-picker v-model="form.endDate" type="date" value-format="YYYY-MM-DD" style="width:100%"/></el-form-item>
        <el-form-item label="优先级"><el-select v-model="form.priority" style="width:100%"><el-option v-for="p in ['高','中','低']" :key="p" :label="p" :value="p"/></el-select></el-form-item>
        <el-form-item label="状态"><el-select v-model="form.status" style="width:100%"><el-option v-for="s in statuses" :key="s" :label="s" :value="s"/></el-select></el-form-item>
        <el-form-item label="完成进度"><el-slider v-model="form.progress" :min="0" :max="100" :step="5"/></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="3"/></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">确定</el-button></template>
    </el-dialog></div>`
});

// 4. Requirement
window.RequirementList = createListPage({
  api: API.requirements, statuses:['待评审','已排期','开发中','测试中','已交付','已驳回'],
  defaultForm: {title:'',proposer:'',priority:'P2',dueDate:'',status:'待评审',description:''},
  rules: {title:[{required:true,message:'请输入需求标题',trigger:'blur'}],proposer:[{required:true,message:'请输入提出人',trigger:'blur'}]},
  template: `<div class="glass-panel"><div class="panel-title">需求管理</div>
    <div class="toolbar"><el-button type="primary" @click="openAdd">+ 新增需求</el-button><el-button type="danger" :disabled="selected.length===0" @click="batchDelete">批量删除</el-button>
    <el-select v-model="filterStatus" placeholder="按状态筛选" clearable style="width:140px"><el-option v-for="s in statuses" :key="s" :label="s" :value="s" /></el-select>
    <el-input v-model="search" placeholder="搜索标题" clearable style="width:200px" /></div>
    <el-table :data="filteredList" @selection-change="v=>selected=v" stripe>
      <el-table-column type="selection" width="50"/><el-table-column type="index" label="#" width="50"/>
      <el-table-column prop="title" label="需求标题" min-width="180"/><el-table-column prop="proposer" label="提出人" width="100"/>
      <el-table-column prop="priority" label="优先级" width="80"><template #default="{row}"><el-tag :type="row.priority==='P0'?'danger':row.priority==='P1'?'warning':row.priority==='P2'?'info':'success'" size="small">{{row.priority}}</el-tag></template></el-table-column>
      <el-table-column prop="dueDate" label="预期交付" width="110"/><el-table-column prop="status" label="状态" width="90"><template #default="{row}"><el-tag size="small">{{row.status}}</el-tag></template></el-table-column>
      <el-table-column label="操作" width="140" fixed="right"><template #default="{row}"><el-button size="small" type="primary" link @click="openEdit(row)">编辑</el-button><el-button size="small" type="danger" link @click="remove(row)">删除</el-button></template></el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editId?'编辑需求':'新增需求'" width="560px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="90px">
        <el-form-item label="需求标题" prop="title"><el-input v-model="form.title"/></el-form-item>
        <el-form-item label="提出人" prop="proposer"><el-input v-model="form.proposer"/></el-form-item>
        <el-form-item label="优先级"><el-select v-model="form.priority" style="width:100%"><el-option v-for="p in ['P0','P1','P2','P3']" :key="p" :label="p" :value="p"/></el-select></el-form-item>
        <el-form-item label="预期交付"><el-date-picker v-model="form.dueDate" type="date" value-format="YYYY-MM-DD" style="width:100%"/></el-form-item>
        <el-form-item label="状态"><el-select v-model="form.status" style="width:100%"><el-option v-for="s in statuses" :key="s" :label="s" :value="s"/></el-select></el-form-item>
        <el-form-item label="需求描述"><el-input v-model="form.description" type="textarea" :rows="3"/></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">确定</el-button></template>
    </el-dialog></div>`
});

// 5. DailyWork
window.DailyWork = {
  template: `<div class="glass-panel"><div class="panel-title">每日工作内容</div>
    <div class="toolbar"><el-button type="primary" @click="openAdd">+ 记录工作</el-button><el-button type="danger" :disabled="selected.length===0" @click="batchDelete">批量删除</el-button>
    <el-date-picker v-model="filterDate" type="date" value-format="YYYY-MM-DD" placeholder="按日期筛选" clearable style="width:160px" /></div>
    <div style="margin-bottom:16px"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
      <el-button-group><el-button size="small" @click="prevMonth">&#8249;</el-button><el-button size="small">{{calYear}}年{{calMonth+1}}月</el-button><el-button size="small" @click="nextMonth">&#8250;</el-button></el-button-group>
      <el-button size="small" @click="goToday">今天</el-button></div>
      <div class="calendar-weekdays"><div class="calendar-weekday" v-for="w in ['日','一','二','三','四','五','六']" :key="w">{{w}}</div></div>
      <div class="calendar-grid"><div class="calendar-cell" v-for="(cell,idx) in calendarCells" :key="idx" :class="{'other-month':!cell.current,'today':cell.date===today,'selected':cell.date===selectedDate}" @click="selectDate(cell.date)"><span class="calendar-day">{{cell.day}}</span><span class="calendar-dot" v-if="hasRecord(cell.date)"></span></div></div>
    </div>
    <el-table :data="filteredList" @selection-change="v=>selected=v" stripe>
      <el-table-column type="selection" width="50"/><el-table-column type="index" label="#" width="50"/>
      <el-table-column prop="date" label="日期" width="110"/><el-table-column prop="content" label="工作内容" min-width="250"/>
      <el-table-column prop="relatedPlan" label="关联计划" width="120"/><el-table-column prop="relatedReq" label="关联需求" width="120"/>
      <el-table-column label="操作" width="140" fixed="right"><template #default="{row}"><el-button size="small" type="primary" link @click="openEdit(row)">编辑</el-button><el-button size="small" type="danger" link @click="remove(row)">删除</el-button></template></el-table-column>
    </el-table>
    <el-dialog v-model="dialogVisible" :title="editId?'编辑记录':'记录工作'" width="500px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="80px">
        <el-form-item label="日期" prop="date"><el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DD" style="width:100%"/></el-form-item>
        <el-form-item label="工作内容" prop="content"><el-input v-model="form.content" type="textarea" :rows="3" placeholder="请输入工作内容"/></el-form-item>
        <el-form-item label="关联计划"><el-input v-model="form.relatedPlan" placeholder="可选"/></el-form-item>
        <el-form-item label="关联需求"><el-input v-model="form.relatedReq" placeholder="可选"/></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">确定</el-button></template>
    </el-dialog></div>`,
  setup(){ const list=ref([]); const selected=ref([]); const filterDate=ref(''); const selectedDate=ref(fmtDate(new Date())); const today=fmtDate(new Date()); const now=new Date(); const calYear=ref(now.getFullYear()); const calMonth=ref(now.getMonth()); const dialogVisible=ref(false); const editId=ref(null); const formRef=ref(null); const form=reactive({date:fmtDate(new Date()),content:'',relatedPlan:'',relatedReq:''}); const rules={date:[{required:true,message:'请选择日期',trigger:'change'}],content:[{required:true,message:'请输入工作内容',trigger:'blur'}]};
    const calendarCells=computed(()=>{const first=new Date(calYear.value,calMonth.value,1); const startDay=first.getDay(); const daysInMonth=new Date(calYear.value,calMonth.value+1,0).getDate(); const cells=[]; for(let i=0;i<startDay;i++){const d=new Date(calYear.value,calMonth.value,-startDay+i+1);cells.push({day:d.getDate(),date:fmtDate(d),current:false});} for(let i=1;i<=daysInMonth;i++){const d=new Date(calYear.value,calMonth.value,i);cells.push({day:i,date:fmtDate(d),current:true});} while(cells.length%7!==0){const last=cells[cells.length-1].date;const d=new Date(last);d.setDate(d.getDate()+1);cells.push({day:d.getDate(),date:fmtDate(d),current:false});} return cells;});
    const filteredList=computed(()=>list.value.filter(i=>!filterDate.value||i.date===filterDate.value).sort((a,b)=>b.date.localeCompare(a.date)));
    function hasRecord(date){return list.value.some(i=>i.date===date);} function selectDate(date){selectedDate.value=date;filterDate.value=date;}
    function prevMonth(){if(calMonth.value===0){calMonth.value=11;calYear.value--;}else calMonth.value--;} function nextMonth(){if(calMonth.value===11){calMonth.value=0;calYear.value++;}else calMonth.value++;} function goToday(){calYear.value=now.getFullYear();calMonth.value=now.getMonth();selectDate(today);}
    async function load(){list.value=await API.dailyWorks.list();} function openAdd(){editId.value=null;Object.assign(form,{date:selectedDate.value||fmtDate(new Date()),content:'',relatedPlan:'',relatedReq:''});dialogVisible.value=true;} function openEdit(row){editId.value=row.id;Object.assign(form,row);dialogVisible.value=true;}
    async function submit(){await formRef.value.validate();if(editId.value){await API.dailyWorks.update(editId.value,{...form});ElMessage.success('更新成功');}else{await API.dailyWorks.create({...form});ElMessage.success('记录成功');}dialogVisible.value=false;load();}
    async function remove(row){await ElMessageBox.confirm('确认删除该记录？','提示',{type:'warning'});await API.dailyWorks.remove(row.id);ElMessage.success('删除成功');load();}
    async function batchDelete(){await ElMessageBox.confirm('确认删除选中的 '+selected.value.length+' 条记录？','提示',{type:'warning'});await API.dailyWorks.batchRemove(selected.value.map(i=>i.id));ElMessage.success('批量删除成功');load();}
    onMounted(load); return {list,selected,filterDate,selectedDate,today,calYear,calMonth,dialogVisible,editId,form,formRef,rules,calendarCells,filteredList,hasRecord,selectDate,prevMonth,nextMonth,goToday,openAdd,openEdit,submit,remove,batchDelete};}
};

// 6. WeeklyReport
window.WeeklyReport = {
  template: `<div class="glass-panel"><div class="panel-title">周报一键汇总</div>
    <div class="toolbar"><el-button type="primary" size="large" @click="generate">&#9889; 生成周报</el-button>
    <el-date-picker v-model="dateRange" type="daterange" value-format="YYYY-MM-DD" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" />
    <el-select v-model="selectedTpl" placeholder="选择模板" style="width:160px"><el-option v-for="t in templates" :key="t.id" :label="t.name" :value="t.id" /></el-select></div>
    <div v-if="reportSections.length>0" class="report-editor">
      <div class="report-section" v-for="(sec,idx) in reportSections" :key="idx"><div class="report-section-title">{{sec.title}}</div><el-input v-model="sec.content" type="textarea" :rows="4" placeholder="请输入内容"/></div>
      <div style="margin-top:16px;display:flex;gap:12px"><el-button type="primary" @click="saveReport">保存周报</el-button><el-button @click="exportReport">导出/复制</el-button></div>
    </div>
    <div v-else class="empty-state"><div class="empty-state-icon">&#128221;</div><div>选择时间范围和模板，点击「生成周报」自动归集数据</div></div>
    <div class="glass-panel" style="margin-top:20px" v-if="history.length>0"><div class="panel-title">历史周报</div>
      <el-table :data="history" size="small"><el-table-column prop="period" label="周期" width="200"/><el-table-column prop="createdAt" label="生成时间" width="180"><template #default="{row}">{{new Date(row.createdAt).toLocaleString()}}</template></el-table-column>
      <el-table-column label="操作" width="160"><template #default="{row}"><el-button size="small" type="primary" link @click="viewHistory(row)">查看</el-button><el-button size="small" type="danger" link @click="delHistory(row)">删除</el-button></template></el-table-column></el-table>
    </div></div>`,
  setup(){ const dateRange=ref([]); const templates=ref([]); const selectedTpl=ref(''); const reportSections=ref([]); const history=ref([]);
    function getWeekRange(){const now=new Date();const day=now.getDay()||7;const monday=new Date(now);monday.setDate(now.getDate()-day+1);const sunday=new Date(monday);sunday.setDate(monday.getDate()+6);return [fmtDate(monday),fmtDate(sunday)];}
    async function load(){templates.value=await API.templates.list();if(templates.value.length>0)selectedTpl.value=templates.value[0].id;dateRange.value=getWeekRange();history.value=await API.weeklyReports.list();}
    async function generate(){if(!dateRange.value||dateRange.value.length!==2){ElMessage.warning('请选择时间范围');return;} const [start,end]=dateRange.value; const [plans,dailyWorks]=await Promise.all([API.plans.list(),API.dailyWorks.list()]); const completed=plans.filter(p=>p.status==='已完成'&&p.endDate>=start&&p.endDate<=end); const inProgress=plans.filter(p=>p.status==='进行中'); const works=dailyWorks.filter(w=>w.date>=start&&w.date<=end);
      const tpl=templates.value.find(t=>t.id===selectedTpl.value)||templates.value[0]; const sections=(tpl&&tpl.sections||[]).map(s=>{let content='';if(s.source==='completed_plans')content=completed.map(p=>'• '+p.title+'（'+(p.project||'')+'）').join('\n');else if(s.source==='in_progress_plans')content=inProgress.map(p=>'• '+p.title+' - 进度'+(p.progress||0)+'%').join('\n');else if(s.source==='daily_works')content=works.map(w=>'['+w.date+'] '+w.content).join('\n');return {title:s.title,content};});
      if(sections.length===0){reportSections.value=[{title:'本周完成',content:completed.map(p=>'• '+p.title).join('\n')},{title:'进行中',content:inProgress.map(p=>'• '+p.title+' - '+(p.progress||0)+'%').join('\n')},{title:'下周计划',content:''},{title:'风险与问题',content:''}];}else{reportSections.value=sections;} ElMessage.success('周报生成成功');}
    async function saveReport(){const text=reportSections.value.map(s=>'【'+s.title+'】\n'+s.content).join('\n\n');await API.weeklyReports.create({period:dateRange.value.join(' ~ '),content:text,sections:reportSections.value});ElMessage.success('周报已保存');history.value=await API.weeklyReports.list();}
    function exportReport(){const text=reportSections.value.map(s=>'【'+s.title+'】\n'+s.content).join('\n\n');navigator.clipboard.writeText(text).then(()=>ElMessage.success('已复制到剪贴板')).catch(()=>ElMessage.error('复制失败，请手动复制'));}
    function viewHistory(row){reportSections.value=row.sections||[{title:'周报内容',content:row.content}];}
    async function delHistory(row){await ElMessageBox.confirm('确认删除该周报？','提示',{type:'warning'});await API.weeklyReports.remove(row.id);ElMessage.success('删除成功');history.value=await API.weeklyReports.list();}
    onMounted(load); return {dateRange,templates,selectedTpl,reportSections,history,generate,saveReport,exportReport,viewHistory,delHistory};}
};

// 7. TemplateCenter
window.TemplateCenter = {
  template: `<div class="glass-panel"><div class="panel-title">模板中心</div>
    <div class="toolbar"><el-button type="primary" @click="openAdd">+ 新建模板</el-button></div>
    <el-table :data="list" stripe><el-table-column type="index" label="#" width="50"/><el-table-column prop="name" label="模板名称" min-width="150"/>
    <el-table-column label="章节数" width="100"><template #default="{row}">{{(row.sections||[]).length}}</template></el-table-column>
    <el-table-column label="类型" width="100"><template #default="{row}"><el-tag v-if="row.isDefault" type="warning" size="small">系统默认</el-tag><el-tag v-else size="small">自定义</el-tag></template></el-table-column>
    <el-table-column label="操作" width="200" fixed="right"><template #default="{row}"><el-button size="small" type="primary" link @click="openEdit(row)">编辑</el-button><el-button size="small" link @click="copyTpl(row)">复制</el-button><el-button size="small" type="danger" link :disabled="row.isDefault" @click="remove(row)">删除</el-button></template></el-table-column></el-table>
    <el-dialog v-model="dialogVisible" :title="editId?'编辑模板':'新建模板'" width="600px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="80px">
        <el-form-item label="模板名称" prop="name"><el-input v-model="form.name"/></el-form-item>
        <el-form-item label="章节配置"><div v-for="(sec,idx) in form.sections" :key="idx" style="display:flex;gap:8px;margin-bottom:8px">
          <el-input v-model="sec.title" placeholder="章节名称" style="flex:1"/>
          <el-select v-model="sec.source" style="width:140px"><el-option label="已完成计划" value="completed_plans"/><el-option label="进行中计划" value="in_progress_plans"/><el-option label="每日工作" value="daily_works"/><el-option label="自由文本" value="free_text"/></el-select>
          <el-button type="danger" link @click="form.sections.splice(idx,1)">删除</el-button></div>
          <el-button size="small" @click="form.sections.push({title:'',source:'free_text'})">+ 添加章节</el-button></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">确定</el-button></template>
    </el-dialog></div>`,
  setup(){ const list=ref([]); const dialogVisible=ref(false); const editId=ref(null); const formRef=ref(null); const form=reactive({name:'',sections:[]}); const rules={name:[{required:true,message:'请输入模板名称',trigger:'blur'}]};
    async function load(){list.value=await API.templates.list();}
    function openAdd(){editId.value=null;Object.assign(form,{name:'',sections:[{title:'本周完成',source:'completed_plans'},{title:'进行中',source:'in_progress_plans'},{title:'下周计划',source:'free_text'},{title:'风险与问题',source:'free_text'}]});dialogVisible.value=true;}
    function openEdit(row){editId.value=row.id;Object.assign(form,JSON.parse(JSON.stringify(row)));if(!form.sections)form.sections=[];dialogVisible.value=true;}
    function copyTpl(row){const copy=JSON.parse(JSON.stringify(row));copy.name=row.name+' 副本';delete copy.id;copy.isDefault=false;API.templates.create(copy).then(()=>{ElMessage.success('复制成功');load();});}
    async function submit(){await formRef.value.validate();if(editId.value){await API.templates.update(editId.value,{...form});ElMessage.success('更新成功');}else{await API.templates.create({...form});ElMessage.success('创建成功');}dialogVisible.value=false;load();}
    async function remove(row){await ElMessageBox.confirm('确认删除该模板？','提示',{type:'warning'});await API.templates.remove(row.id);ElMessage.success('删除成功');load();}
    onMounted(load); return {list,dialogVisible,editId,form,formRef,rules,openAdd,openEdit,copyTpl,submit,remove};}
};


// 8. CustomerTrack - 项目进展跟踪
window.CustomerTrack = {
  template: `<div class="glass-panel"><div class="panel-title">项目进展跟踪</div>
    <div class="toolbar"><el-button type="primary" @click="openAdd">+ 新增记录</el-button><el-button type="danger" :disabled="selected.length===0" @click="batchDelete">批量删除</el-button>
    <el-select v-model="filterStatus" placeholder="按状态筛选" clearable style="width:160px"><el-option v-for="s in statusOptions" :key="s" :label="s" :value="s" /></el-select>
    <el-input v-model="search" placeholder="搜索委托单位/样品名称" clearable style="width:220px" /></div>
    <div style="overflow-x:auto"><el-table :data="filteredList" @selection-change="v=>selected=v" stripe size="small" style="min-width:2400px">
      <el-table-column type="selection" width="45" fixed="left"/><el-table-column type="index" label="序号" width="55" fixed="left"/>
      <el-table-column prop="entrustDate" label="委托日期" width="100"/><el-table-column prop="sampleReceived" label="样品是否收到" width="100"><template #default="{row}"><el-tag :type="row.sampleReceived==='是'?'success':'info'" size="small">{{row.sampleReceived}}</el-tag></template></el-table-column>
      <el-table-column prop="agreeDate" label="约定完成日期" width="100"/><el-table-column prop="sampleSource" label="客户送样/委托送样" width="120"/><el-table-column prop="sampleNo" label="样品编号" width="100"/><el-table-column prop="sampleLabel" label="样品标签" width="100"/><el-table-column prop="companyName" label="委托单位/样品名称" min-width="160"/>
      <el-table-column prop="entrustProgress" label="委托书进展" width="100"/><el-table-column prop="contractReview" label="合同评审" width="90"/><el-table-column prop="taskSheet" label="任务单" width="90"/><el-table-column prop="procedureSheet" label="程序表" width="90"/><el-table-column prop="testing" label="检测" width="90"/><el-table-column prop="reportReview" label="报告审核情况" width="110"/><el-table-column prop="paymentStatus" label="付款情况" width="90"/><el-table-column prop="invoiceStatus" label="开票情况" width="90"/><el-table-column prop="reportIssue" label="报告发放情况" width="110"/><el-table-column prop="reportSystem" label="报告系统录入" width="110"/><el-table-column prop="follower" label="跟进人" width="80"/><el-table-column prop="tester" label="检测人" width="80"/>
      <el-table-column label="操作" width="130" fixed="right"><template #default="{row}"><el-button size="small" type="primary" link @click="openEdit(row)">编辑</el-button><el-button size="small" type="danger" link @click="remove(row)">删除</el-button></template></el-table-column>
    </el-table></div>
    <el-dialog v-model="dialogVisible" :title="editId?'编辑记录':'新增记录'" width="90%" top="5vh">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="120px">
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item label="委托日期" prop="entrustDate"><el-date-picker v-model="form.entrustDate" type="date" value-format="YYYY-MM-DD" style="width:100%"/></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="样品是否收到" prop="sampleReceived"><el-select v-model="form.sampleReceived" style="width:100%"><el-option label="是" value="是"/><el-option label="否" value="否"/></el-select></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="约定完成日期"><el-date-picker v-model="form.agreeDate" type="date" value-format="YYYY-MM-DD" style="width:100%"/></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="客户送样/委托送样"><el-select v-model="form.sampleSource" style="width:100%"><el-option label="客户送样" value="客户送样"/><el-option label="委托送样" value="委托送样"/></el-select></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="样品编号"><el-input v-model="form.sampleNo"/></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="样品标签"><el-input v-model="form.sampleLabel"/></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="委托单位/样品名称" prop="companyName"><el-input v-model="form.companyName"/></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="跟进人"><el-input v-model="form.follower"/></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="检测人"><el-input v-model="form.tester"/></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="委托书进展"><el-select v-model="form.entrustProgress" style="width:100%"><el-option v-for="s in progressOptions" :key="s" :label="s" :value="s"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="合同评审"><el-select v-model="form.contractReview" style="width:100%"><el-option v-for="s in simpleOptions" :key="s" :label="s" :value="s"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="任务单"><el-select v-model="form.taskSheet" style="width:100%"><el-option v-for="s in simpleOptions" :key="s" :label="s" :value="s"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="程序表"><el-select v-model="form.procedureSheet" style="width:100%"><el-option v-for="s in simpleOptions" :key="s" :label="s" :value="s"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="检测"><el-select v-model="form.testing" style="width:100%"><el-option v-for="s in progressOptions" :key="s" :label="s" :value="s"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="报告审核情况"><el-select v-model="form.reportReview" style="width:100%"><el-option v-for="s in progressOptions" :key="s" :label="s" :value="s"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="付款情况"><el-select v-model="form.paymentStatus" style="width:100%"><el-option label="未付款" value="未付款"/><el-option label="部分付款" value="部分付款"/><el-option label="已付款" value="已付款"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="开票情况"><el-select v-model="form.invoiceStatus" style="width:100%"><el-option label="未开票" value="未开票"/><el-option label="已开票" value="已开票"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="报告发放情况"><el-select v-model="form.reportIssue" style="width:100%"><el-option label="未发放" value="未发放"/><el-option label="已发放" value="已发放"/></el-select></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="报告系统录入"><el-select v-model="form.reportSystem" style="width:100%"><el-option label="未录入" value="未录入"/><el-option label="已录入" value="已录入"/></el-select></el-form-item></el-col>
        </el-row>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">确定</el-button></template>
    </el-dialog></div>`,
  setup(){ const list=ref([]); const selected=ref([]); const search=ref(''); const filterStatus=ref(''); const statusOptions=['未开始','进行中','已完成','已取消']; const progressOptions=['未开始','进行中','已完成']; const simpleOptions=['未开始','已完成']; const dialogVisible=ref(false); const editId=ref(null); const formRef=ref(null);
    const defaultForm={entrustDate:'',sampleReceived:'否',agreeDate:'',sampleSource:'客户送样',sampleNo:'',sampleLabel:'',companyName:'',entrustProgress:'未开始',contractReview:'未开始',taskSheet:'未开始',procedureSheet:'未开始',testing:'未开始',reportReview:'未开始',paymentStatus:'未付款',invoiceStatus:'未开票',reportIssue:'未发放',reportSystem:'未录入',follower:'',tester:''};
    const form=reactive({...defaultForm}); const rules={entrustDate:[{required:true,message:'请选择委托日期',trigger:'change'}],sampleReceived:[{required:true,message:'请选择',trigger:'change'}],companyName:[{required:true,message:'请输入委托单位/样品名称',trigger:'blur'}]};
    const filteredList=computed(()=>list.value.filter(i=>(!filterStatus.value||i.entrustProgress===filterStatus.value||i.testing===filterStatus.value)&&(!search.value||(i.companyName||'').includes(search.value)||(i.sampleNo||'').includes(search.value))));
    async function load(){list.value=await API.customers.list();} function openAdd(){editId.value=null;Object.assign(form,{...defaultForm,entrustDate:fmtDate(new Date())});dialogVisible.value=true;} function openEdit(row){editId.value=row.id;Object.assign(form,row);dialogVisible.value=true;}
    async function submit(){await formRef.value.validate();if(editId.value){await API.customers.update(editId.value,{...form});ElMessage.success('更新成功');}else{await API.customers.create({...form});ElMessage.success('新增成功');}dialogVisible.value=false;load();}
    async function remove(row){await ElMessageBox.confirm('确认删除该记录？','提示',{type:'warning'});await API.customers.remove(row.id);ElMessage.success('删除成功');load();}
    async function batchDelete(){await ElMessageBox.confirm('确认删除选中的 '+selected.value.length+' 条记录？','提示',{type:'warning'});await API.customers.batchRemove(selected.value.map(i=>i.id));ElMessage.success('批量删除成功');load();}
    onMounted(load); return {list,selected,search,filterStatus,statusOptions,progressOptions,simpleOptions,dialogVisible,editId,form,formRef,rules,filteredList,openAdd,openEdit,submit,remove,batchDelete};}
};

// 9. PurchaseOrder
window.PurchaseOrder = {
  template: `<div class="glass-panel"><div class="panel-title">采购订单管理</div>
    <div class="toolbar"><el-button type="primary" @click="openAdd">+ 新增采购单</el-button><el-button type="danger" :disabled="selected.length===0" @click="batchDelete">批量删除</el-button>
    <el-select v-model="filterStatus" placeholder="按状态筛选" clearable style="width:140px"><el-option v-for="s in statuses" :key="s" :label="s" :value="s" /></el-select>
    <el-input v-model="searchSupplier" placeholder="按供应商搜索" clearable style="width:200px" /></div>
    <el-table :data="filteredList" @selection-change="v=>selected=v" stripe>
      <el-table-column type="selection" width="50"/><el-table-column type="index" label="#" width="50"/>
      <el-table-column prop="orderNo" label="采购单号" width="160"><template #default="{row}"><el-link type="primary" @click="viewDetail(row)">{{row.orderNo}}</el-link></template></el-table-column>
      <el-table-column prop="supplier" label="供应商名称" min-width="140"/><el-table-column prop="item" label="采购物品" min-width="140"/>
      <el-table-column prop="quantity" label="数量" width="80"/><el-table-column prop="unitPrice" label="单价" width="100"><template #default="{row}">¥{{row.unitPrice}}</template></el-table-column>
      <el-table-column label="金额" width="110"><template #default="{row}">¥{{(row.quantity*row.unitPrice).toFixed(2)}}</template></el-table-column>
      <el-table-column prop="purchaseDate" label="采购日期" width="110"/><el-table-column prop="arriveDate" label="预计到货" width="110"/>
      <el-table-column prop="status" label="状态" width="90"><template #default="{row}"><el-tag :type="row.status==='已到货'?'success':row.status==='已审核'?'warning':row.status==='已取消'?'info':'danger'" size="small">{{row.status}}</el-tag></template></el-table-column>
      <el-table-column label="操作" width="140" fixed="right"><template #default="{row}"><el-button size="small" type="primary" link @click="openEdit(row)">编辑</el-button><el-button size="small" type="danger" link @click="remove(row)">删除</el-button></template></el-table-column>
    </el-table>
    <div class="purchase-total"><span class="purchase-total-label">采购总金额（所有订单）</span><span class="purchase-total-value">¥{{totalAmount.toFixed(2)}}</span></div>
    <el-dialog v-model="dialogVisible" :title="editId?'编辑采购单':'新增采购单'" width="600px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="采购单号"><el-input v-model="form.orderNo" disabled /></el-form-item>
        <el-form-item label="供应商名称" prop="supplier"><el-input v-model="form.supplier"/></el-form-item>
        <el-form-item label="采购物品" prop="item"><el-input v-model="form.item"/></el-form-item>
        <el-form-item label="数量" prop="quantity"><el-input-number v-model="form.quantity" :min="1" style="width:100%"/></el-form-item>
        <el-form-item label="单价" prop="unitPrice"><el-input-number v-model="form.unitPrice" :min="0" :precision="2" style="width:100%"/></el-form-item>
        <el-form-item label="采购日期" prop="purchaseDate"><el-date-picker v-model="form.purchaseDate" type="date" value-format="YYYY-MM-DD" style="width:100%"/></el-form-item>
        <el-form-item label="预计到货" prop="arriveDate"><el-date-picker v-model="form.arriveDate" type="date" value-format="YYYY-MM-DD" style="width:100%"/></el-form-item>
        <el-form-item label="状态"><el-select v-model="form.status" style="width:100%"><el-option v-for="s in statuses" :key="s" :label="s" :value="s"/></el-select></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible=false">取消</el-button><el-button type="primary" @click="submit">确定</el-button></template>
    </el-dialog>
    <el-dialog v-model="detailVisible" title="采购单详情" width="500px">
      <div v-if="detail"><div class="detail-row"><span class="detail-label">采购单号</span><span class="detail-value">{{detail.orderNo}}</span></div>
      <div class="detail-row"><span class="detail-label">供应商</span><span class="detail-value">{{detail.supplier}}</span></div>
      <div class="detail-row"><span class="detail-label">采购物品</span><span class="detail-value">{{detail.item}}</span></div>
      <div class="detail-row"><span class="detail-label">数量</span><span class="detail-value">{{detail.quantity}}</span></div>
      <div class="detail-row"><span class="detail-label">单价</span><span class="detail-value">¥{{detail.unitPrice}}</span></div>
      <div class="detail-row"><span class="detail-label">总金额</span><span class="detail-value" style="color:#ffd700;font-weight:bold">¥{{(detail.quantity*detail.unitPrice).toFixed(2)}}</span></div>
      <div class="detail-row"><span class="detail-label">采购日期</span><span class="detail-value">{{detail.purchaseDate}}</span></div>
      <div class="detail-row"><span class="detail-label">预计到货</span><span class="detail-value">{{detail.arriveDate}}</span></div>
      <div class="detail-row"><span class="detail-label">状态</span><span class="detail-value">{{detail.status}}</span></div></div>
      <template #footer><el-button @click="detailVisible=false">关闭</el-button></template>
    </el-dialog></div>`,
  setup(){ const list=ref([]); const selected=ref([]); const searchSupplier=ref(''); const filterStatus=ref(''); const statuses=['待审核','已审核','已到货','已取消']; const dialogVisible=ref(false); const detailVisible=ref(false); const editId=ref(null); const formRef=ref(null); const detail=ref(null);
    const form=reactive({orderNo:'',supplier:'',item:'',quantity:1,unitPrice:0,purchaseDate:'',arriveDate:'',status:'待审核'});
    const rules={supplier:[{required:true,message:'请输入供应商名称',trigger:'blur'}],item:[{required:true,message:'请输入采购物品',trigger:'blur'}],quantity:[{required:true,message:'请输入数量',trigger:'change'}],unitPrice:[{required:true,message:'请输入单价',trigger:'change'}],purchaseDate:[{required:true,message:'请选择采购日期',trigger:'change'}],arriveDate:[{required:true,message:'请选择预计到货日期',trigger:'change'}]};
    const filteredList=computed(()=>list.value.filter(i=>(!filterStatus.value||i.status===filterStatus.value)&&(!searchSupplier.value||(i.supplier||'').includes(searchSupplier.value))));
    const totalAmount=computed(()=>list.value.reduce((sum,i)=>sum+(i.quantity*i.unitPrice),0));
    async function load(){list.value=await API.purchases.list();} function openAdd(){editId.value=null;Object.assign(form,{orderNo:API.purchases.genOrderNo(),supplier:'',item:'',quantity:1,unitPrice:0,purchaseDate:fmtDate(new Date()),arriveDate:'',status:'待审核'});dialogVisible.value=true;} function openEdit(row){editId.value=row.id;Object.assign(form,row);dialogVisible.value=true;} function viewDetail(row){detail.value=row;detailVisible.value=true;}
    async function submit(){await formRef.value.validate();if(editId.value){await API.purchases.update(editId.value,{...form});ElMessage.success('更新成功');}else{await API.purchases.create({...form});ElMessage.success('新增成功');}dialogVisible.value=false;load();}
    async function remove(row){await ElMessageBox.confirm('确认删除该采购单？','提示',{type:'warning'});await API.purchases.remove(row.id);ElMessage.success('删除成功');load();}
    async function batchDelete(){await ElMessageBox.confirm('确认删除选中的 '+selected.value.length+' 条采购单？','提示',{type:'warning'});await API.purchases.batchRemove(selected.value.map(i=>i.id));ElMessage.success('批量删除成功');load();}
    onMounted(load); return {list,selected,searchSupplier,filterStatus,statuses,dialogVisible,detailVisible,editId,form,formRef,rules,detail,filteredList,totalAmount,openAdd,openEdit,viewDetail,submit,remove,batchDelete};}
};

// 10. Chat
window.ChatPage = {
  template: `<div class="chat-container">
    <div class="chat-sidebar"><div class="chat-friend" v-for="f in friends" :key="f.name" :class="{active:activeFriend===f.name}" @click="selectFriend(f)"><div class="chat-friend-avatar">{{f.avatar}}</div><div class="chat-friend-name">{{f.name}}</div></div></div>
    <div class="chat-main">
      <div class="chat-header">{{activeFriend||'请选择联系人'}}</div>
      <div class="chat-messages" ref="msgBox">
        <div v-if="!activeFriend" class="empty-state"><div class="empty-state-icon">&#128172;</div><div>选择左侧联系人开始聊天</div></div>
        <div v-else v-for="(msg,idx) in messages" :key="idx" class="chat-msg" :class="{self:msg.self}"><div class="chat-msg-avatar">{{msg.self?'我':activeFriendAvatar}}</div><div class="chat-msg-bubble">{{msg.content}}</div></div>
      </div>
      <div class="chat-input-area" v-if="activeFriend"><el-input v-model="inputText" placeholder="输入消息..." @keyup.enter="send" /><el-button type="primary" @click="send">发送</el-button></div>
    </div></div>`,
  setup(){ const friends=[{name:'张三',avatar:'张'},{name:'李四',avatar:'李'},{name:'王五',avatar:'王'}]; const activeFriend=ref(''); const activeFriendAvatar=ref(''); const messages=ref([]); const inputText=ref(''); const msgBox=ref(null); const allMsgs={};
    function selectFriend(f){activeFriend.value=f.name;activeFriendAvatar.value=f.avatar;if(!allMsgs[f.name])allMsgs[f.name]=[];messages.value=allMsgs[f.name];setTimeout(()=>{if(msgBox.value)msgBox.value.scrollTop=msgBox.value.scrollHeight;},50);}
    function send(){if(!inputText.value.trim())return;messages.value.push({self:true,content:inputText.value.trim()});inputText.value='';setTimeout(()=>{if(msgBox.value)msgBox.value.scrollTop=msgBox.value.scrollHeight;},50);setTimeout(()=>{const replies=['好的，收到','我看看','没问题','稍等一下','可以的','这个我了解一下'];messages.value.push({self:false,content:replies[Math.floor(Math.random()*replies.length)]});setTimeout(()=>{if(msgBox.value)msgBox.value.scrollTop=msgBox.value.scrollHeight;},50);},800);}
    return {friends,activeFriend,activeFriendAvatar,messages,inputText,msgBox,selectFriend,send};}
};

// 11. Settings
window.SettingsPage = {
  template: `<div class="glass-panel" style="max-width:600px"><div class="panel-title">个人设置</div>
    <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
      <el-form-item label="用户名" prop="userName"><el-input v-model="form.userName" placeholder="请输入用户名"/></el-form-item>
      <el-form-item label="公司名称" prop="companyName"><el-input v-model="form.companyName" placeholder="请输入公司名称"/></el-form-item>
      <el-form-item><el-button type="primary" @click="save">保存设置</el-button></el-form-item>
    </el-form>
    <el-alert title="提示" type="info" :closable="false" style="margin-top:20px"><p>修改公司名称后，顶部导航栏会实时更新显示。</p><p>所有设置保存在浏览器 localStorage 中，清除浏览器数据会丢失。</p></el-alert></div>`,
  setup(){ const formRef=ref(null); const form=reactive({userName:'',companyName:''}); const rules={userName:[{required:true,message:'请输入用户名',trigger:'blur'}],companyName:[{required:true,message:'请输入公司名称',trigger:'blur'}]};
    async function load(){const s=await API.settings.get();Object.assign(form,s);}
    async function save(){await formRef.value.validate();await API.settings.save({...form});ElMessage.success('设置已保存');window.dispatchEvent(new CustomEvent('settings-updated',{detail:{...form}}));}
    onMounted(load); return {form,formRef,rules,save};}
};

