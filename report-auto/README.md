# 检验检测报告自动生成（report_auto）

上传委托书 → 自动解析 → 界面确认/修改 → 选标准与检验类别 → 一键生成符合公司现有版式的 `.docx` 检验检测报告。

- 检测项目清单、顺序、单位、条款号**全部**由 `config/standards/*.json` 驱动，程序里没有任何 JB/T 10216 的项目。
- 检测数据页是**一张连续表格**，表头跨页自动重复，数据行允许跨页拆分（页底不会留大片空白）。
- 新增标准 = 新增一个 JSON，不用改一行代码。
- 解析结果全部回显在界面上，可编辑后再生成；解析不到的字段留空，绝不编造。

---

## 1. 环境要求

| 项目 | 说明 |
| --- | --- |
| 系统 | Windows 10/11（`.doc` 上传需要装 Word；只用 `.docx` 的话 Windows/macOS/Linux 都行） |
| Python | 3.10 及以上（实测 3.13） |
| 依赖 | python-docx、fastapi、uvicorn、python-multipart；上传 PDF 委托书再加 pdfplumber |

## 2. 安装

```powershell
cd report_auto
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # PowerShell；cmd 用 .venv\Scripts\activate.bat
pip install -r requirements.txt
```

## 3. 启动

```powershell
python -m uvicorn app:app --port 8000
```

浏览器打开 <http://127.0.0.1:8000> 即可。

> 端口被占用就换一个：`--port 8010`。
> 双击启动可新建 `启动.bat`，内容两行：`cd /d %~dp0` 和 `python -m uvicorn app:app --port 8000`。

## 4. 界面使用流程

1. **上传委托书**：选择 `.docx`（或 `.doc` / `.pdf`），点「解析委托书」。解析结果自动回填，并会按"检验检测依据"自动选好标准和检验类别。
2. **选标准与类别**：下拉里自动列出 `config/standards/` 下所有标准；检验类别取该标准 JSON 里的 `types` 键（型式检验 / 委托检验）。
3. **核对字段**：未解析到的字段会在提示里列出来，手工补上即可。检验检测依据默认填配置里的完整清单。
4. **核对数据行**：「技术要求 / 检验结果 / 单项评价」三列可直接改（结果和评价留空或填 `/`，打印后手写也行）。**序号、项目、单位、条款是只读的**——顺序由配置文件说了算，界面改不了。
5. **生成**：点「生成 .docx 报告」，出现下载链接。文件名形如 `委托单位-JB-T-10216-2025-型式检验-20261217.docx`。

## 5. 不启界面也能用（命令行）

```powershell
python -c "import parser,generator,json; f=parser.parse_entrust(r'D:\委托书.docx')['fields']; print(generator.build_report({'standard_id':'JBT10216-2025','test_type':'型式检验','fields':{'client':f['applicant'],'sample_name':f['sample_name']}}, 'out.docx'))"
```

## 6. 项目结构

```
report_auto/
├─ app.py                      FastAPI：/api/standards /api/rows /api/parse /api/generate /api/download
├─ parser.py                   委托书解析（.docx / .doc / .pdf）
├─ generator.py                读 JSON 配置 + 填模板 + 生成连续数据表（cantSplit + 分组绑定）
├─ layout.py                   分页装箱 + 非末页撑满（Word COM 读页码 + pdfplumber 量底边 + tcMar 补高）
├─ docxutil.py                 Word OOXML 工具层（占位符、单元格、边框、列宽、表头重复、内边距等）
├─ config/
│  └─ standards/
│     └─ JBT10216-2025.json    JB/T 10216-2025 电控配电用电缆桥架
├─ templates/
│  └─ report_template.docx     报告模板（封面 + 样品信息表 + 页眉页脚 + 占位符）
├─ static/
│  └─ index.html               单页界面
├─ tools/
│  └─ build_template.py        从案例 docx 重新生成模板（换版式时才用）
├─ uploads/                    上传的委托书（自动创建）
├─ outputs/                    生成的报告（自动创建）
├─ requirements.txt
└─ README.md
```

## 7. JSON 配置说明

文件放在 `config/standards/`，文件名（去掉 `.json`）就是标准的 `standard_id`。启动时自动扫描，**新增文件即新增标准**。

```json
{
  "standard": "JB/T 10216-2025",
  "name": "电控配电用电缆桥架",
  "aliases": ["JB/T10216", "10216-2025"],
  "judge_basis": "JB/T 10216-2025《电控配电用电缆桥架》",
  "test_basis": ["JB/T 10216-2025", "GB/T 1804-2000", "..."],
  "conclusion_template": "样品经检验，所检项目符合标准 {standard} 规定的要求，检验结论为合格。",
  "remark_default": "",
  "types": {
    "型式检验": [
      { "seq": "1", "item": "外观", "unit": "—", "clause": "5.3.2", "requirement": "..." },
      { "seq": "2", "item": "制造精度", "unit": "—", "clause": "5.3.8", "requirement": "...",
        "children": [
          { "seq": "2.1", "item": "制造精度", "sub": "直线段长度", "unit": "mm", "clause": "5.3.8.1", "requirement": "2000±2" }
        ]
      }
    ],
    "委托检验": [ "...同上结构，项目可以更少，但顺序沿用同一套..." ]
  }
}
```

| 字段 | 必填 | 作用 |
| --- | --- | --- |
| `standard` | 是 | 标准号，显示在下拉框、封面/信息表的"检验检测依据"里 |
| `name` | 是 | 标准名称 |
| `aliases` | 否 | 用于从委托书"依据"文本里自动匹配标准（模糊匹配，忽略空格大小写） |
| `types` | 是 | 对象，键就是界面上"检验类别"下拉的选项，值是该类别下的项目数组 |
| `judge_basis` / `test_basis` | 否 | 判定依据 / 检验检测依据的默认文本，会预填到界面 |
| `conclusion_template` | 否 | 结论默认文字，`{standard}` 会替换成标准号 |
| `remark_default` | 否 | 备注默认值 |

项目条目字段：

| 字段 | 说明 |
| --- | --- |
| `seq` | 序号，字符串（`"2"`、`"2.1"`、`"3.1.2"`），原样输出 |
| `item` | 检验项目名；子项填父项名，由程序自动纵向合并 |
| `sub` | 子项名（可选）。有 `sub` 时序号/项目两列按连续相同的 `seq+item` 合并 |
| `unit` | 单位，缺省 `—` |
| `clause` | 条款号（界面只读展示，方便核对） |
| `requirement` | 技术要求，支持 `^{上标}` `_{下标}` 与 `\n` 换行 |
| `result` / `evaluation` | 默认检验结果 / 单项评价，一般留空 |
| `group` | 可选，`true` 时界面打个「组」标签，仅提示用 |
| `children` | 子项数组，按数组顺序紧跟父项输出 |

## 8. 模板与占位符

模板 `templates/report_template.docx` 由案例报告改造而来：封面浮动表、样品信息表、页眉（检验检测报告 + `No.` + `第 N 页 共 M 页` 域）、页脚（地址/电话/官网/邮箱）都是原样保留的，只有数据部分换成 `{{占位符}}`。

`fields` 字典的键就是占位符名，改哪个填哪个：

| 占位符 | 说明 |
| --- | --- |
| `report_no` | 报告编号（`No.` 后面那段） |
| `test_type` | 检验类别（封面 + 信息表共用） |
| `client` / `client_address` | 委托单位 / 地址（地址换行写） |
| `manufacturer` / `manufacturer_address` | 生产单位 / 地址 |
| `sample_name` / `sample_desc` / `sample_qty` / `sample_no` | 样品名称 / 描述 / 数量 / 编号 |
| `phone` | 联系电话 |
| `receipt_way` / `receipt_date` / `test_period` | 送样方式 / 收样日期 / 检测日期 |
| `test_basis` / `judge_basis` | 检验检测依据（每行一条）/ 判定依据 |
| `conclusion` / `issue_date_cn` | 检验结论 / 签发日期 |
| `remark` | 备注 |
| `approver` / `reviewer` / `editor` | 批准 / 审核 / 编制 |

生成后若接口返回 `unfilled_placeholders` 非空，说明模板里还有没被替换的占位符，对照上表补 `fields` 即可。

## 9. 分页与"非末页撑满"是怎么做的

1. **一张连续表**：所有项目一次性 `add_row` 到同一张 7 列表格（序号 / 项目 / 子项 / 单位 / 技术要求 / 结果 / 评价，表头把"项目 + 子项"横跨合并），不按项目拆表。
2. **单行绝不跨页**：每一行都写 `<w:cantSplit/>`，长行（盐雾试验那种十几行技术要求）整行下移，不会再出现"上一页露头、下一页只剩续行"。
3. **分组整块不拆**：配置里连续同 `seq`+`item` 的行算一组，组内除最后一行外全部设 `keep_with_next`，整组放不下就一起下移。
4. **表头只第一行设 `tblHeader`**，跨页自动重复；表格后垫 1pt 字号 + 固定 1pt 行距的空段落，再写"====== 报告结束 ======"，不会多出空白页。
5. **非末页撑满**（`layout.py`）：因为禁止拆行，页底会自然留白，程序用实测的方式把这点空白摊掉：
   - 先按自然高度生成**草稿** docx；
   - **Word COM** 读每行落在第几页（纵向合并时 `Rows` 集合不可用，改用第 5 列单元格的 `RowIndex` + `Information(3)`）；
   - **Word 转 PDF**，`pdfplumber` 读每页数据表底边与页面下边界（A4 高 − 2.54cm 页边距）；
   - 把"下边界 − 表格底边 − 余量"按行数**均摊到本页各行的单元格上下内边距 `<w:tcMar>`**，重新生成；
   - 再读一遍复核页数 / 每页行数 / 每页底边，不达标就按残差再修一轮（最多 3 轮）。
6. **最后一页不撑**，表格自然收尾。
7. 表格用固定布局 + 显式列宽（合计 10772 twips = A4 减左右页边距），单元格垂直居中、左右缩进 80 twips，长文本自动换行不撑破列。
8. 封面表保留原来的**浮动表（tblpPr）**定位，靠文字环绕把样品信息表自然挤到第 2 页 —— 不要手工加分页符，加了会出现空白页。
9. **合并规则**：配置里连续几条记录只要 `seq` + `item` 相同，程序就自动纵向合并"序号 / 检验项目"两列（单位也相同就连单位一起合并）。所以"2 制造精度"下的 2.1~2.5、"6 表面防护层厚度试验"的两条技术要求、"8 保护电路连续性"的两条判据，都不需要特殊写法 —— 配置里重复写 `seq`/`item` 即可，序号只出现一次，和案例报告一致。

> 实测：型式检验 20 行 → 数据 2 页，第一页行数 10、底边余量 4.3pt（≈1.5mm），第二页自然收尾；委托检验 14 行 → 13 行在前页且填满（余量 4.4pt），"11 标志"独占末页（该行本身高 122pt，两页放不下是真实排版结果）。

## 10. 新增一个标准（3 步）

1. 复制 `config/standards/JBT10216-2025.json` 为 `JBT13994-2021.json`。
2. 改 `standard` / `name` / `aliases` / `types` 里的项目（顺序就是生成顺序）。
3. 刷新界面（重启服务更保险），下拉框里就有新标准了。

## 11. 常见问题

| 现象 | 处理 |
| --- | --- |
| 上传 `.doc` 报错 | 需要本机安装 Word（程序用 Word COM 转 `.docx`）。或手动另存为 `.docx` 再上传 |
| 上传 PDF 报错 | `pip install pdfplumber`；扫描件 PDF 没有文字层，解析不出来，请用 `.docx` |
| 生成时报 `PermissionError` | 报告正被 Word 打开着。关掉 Word，或先 `Get-Process WINWORD \| Stop-Process -Force` |
| 生成要等 10~20 秒 | 正常：排版要跑两轮"Word 转 PDF + 量底边"。`layout` 返回 `stretched` 说明撑满生效 |
| 返回 `layout: natural` | 本机没装 Word 或转换失败，退回不撑满的自然版式，`warnings` 里有原因 |
| 解析字段跑偏/为空 | 委托书版式差异太大时，界面手工改；字段名匹配规则在 `parser.py` 的 `LABEL_RULES`，加一行关键词即可 |
| 下拉框没有新标准 | JSON 语法错误（用 `python -m json.tool xxx.json` 检查），或服务没刷新 |
| 想改公司地址/电话/页脚 | 改模板 `templates/report_template.docx` 的页脚即可，代码不用动 |

## 12. 验收自查

- [x] 上传委托书 `.docx`，字段解析并回显（委托单位/地址/联系人/电话/生产单位+地址/样品名称/规格型号/数量/生产日期/依据/类别/项目/备注）
- [x] 选 JB/T 10216-2025 + 型式检验 → 11 大项、20 行（含 2.1~2.5、安全工作载荷、极限加载）连续数据表
- [x] 任意检测行在 Word/PDF 里不跨页断开（每行 `cantSplit`，分组 `keep_with_next`）
- [x] 跨页表头重复；非末页底边余量 4.3pt / 4.4pt（≈1.5mm），无大块空白
- [x] 最后一页自然收尾，不强行撑满
- [x] 切委托检验 → 14 行，项目变化但顺序与格式不变
- [x] 新增 `standards/XXX.json` → 界面自动出现
- [x] 生成的 `.docx` 正常打开（Word 转 PDF 复核通过），版式对齐案例
