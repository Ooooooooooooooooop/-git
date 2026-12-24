# 江苏苏电质量检测 · 代码仓库

江苏苏电质量检测（jssdtc.com）相关系统的源码归档。按项目分类存放，每个目录对应一套可独立部署的项目。

## 目录结构

```
wordpress/                  官网 jssdtc.com（WordPress + Astra）
├── themes/sudian-child/    自研子主题：页头页脚、首页、检测中心、新闻详情由代码输出
├── plugins/
│   ├── sudian-cert/        证书查询接口：证书编号 + 身份证后六位双要素校验（REST API）
│   ├── sudian-cert-render/ 证书查询页渲染：绕过 WP 文本过滤，原样输出 HTML
│   ├── sudian-cert-page/   证书查询页（早期版本，已被 render 替代）
│   ├── sudian-navfix/      导航菜单修复补丁
│   └── sudian-inquiry/     在线询价：接收表单并推送邮件 + 钉钉机器人
└── build-tools/            插件打包脚本（生成可上传的 zip）

report-auto/                检测报告自动生成（Python + Flask）
                            上传原始记录 → 解析 → 按模板生成 docx 报告

weekly-report/              周报管理系统（纯前端，浏览器 localStorage 存储）

tools/
├── douyin-cover/           抖音封面生成器（Python + PyQt）
└── lunch-wheel/            午餐转盘（单页 HTML）

docs/web-pages/             成品单页（可直接部署的 HTML）
├── 委托书生成器.html        检验检测委托书在线生成，纯前端无后端
├── 检测能力查询与询价.html   检测项目检索 + 在线询价
├── 职业培训合格证书查询.html  证书查询页（证书编号 + 身份证后六位）
└── 报告查询页-整站风格版.html 报告查询页整站风格版
```

## 各项目技术栈

| 项目 | 技术栈 | 部署方式 |
| --- | --- | --- |
| sudian-child 主题 | PHP 7.4+ / WordPress 6+ | 上传到 `wp-content/themes/` |
| sudian-cert 系列插件 | PHP 8.x / WordPress REST API | 上传 zip 到后台插件页 |
| sudian-inquiry | PHP 8.x / 邮件 / 钉钉 Webhook | 同上 |
| report-auto | Python 3.10+ / Flask / python-docx | 独立运行，`pip install -r requirements.txt` |
| weekly-report | 原生 HTML/CSS/JS | 静态托管即可 |
| douyin-cover | Python 3.10+ / PyQt / Pillow | 本地运行，`python main.py` |
| 单页 HTML | 原生 HTML/CSS/JS | 直接放到网站目录 |

## 未纳入仓库的内容

以下内容因体积或性质原因未提交，需要时从 `D:\豆包下载` 对应分类目录获取：

- **图片素材**：主题 `assets/img`、uploads 补丁里的图片（体积大，走网站上传）
- **文档模板**：`report-auto` 里的 `.docx` 报告模板（二进制，2.4MB）
- **字体与输出**：抖音封面生成器的 `fonts/`、`output/`、`dist/`（打包产物）
- **调试脚本**：`check-*.py`、`diff-*.py` 等临时验证脚本

## 部署提醒

1. 主题和插件改完，需要在 WordPress 后台重新上传 zip 覆盖。
2. 证书查询页依赖 `sudian-cert` + `sudian-cert-render` 两个插件同时启用。
3. 询价插件的邮件和钉钉通知，需要在「询价记录 → 通知设置」里填 SMTP 与 Webhook 地址。
4. 修改 PHP 文件后如出现白屏，优先检查语法（缺分号、括号不匹配），可用 `php -l 文件名` 校验。