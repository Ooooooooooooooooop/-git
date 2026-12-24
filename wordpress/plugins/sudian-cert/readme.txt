=== 苏电证书查询 ===
Contributors: jssdtc
Tags: certificate, verification, rest-api
Requires at least: 5.8
Tested up to: 6.7
Requires PHP: 7.4
Stable tag: 1.0.0
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

职业培训合格证书数据管理（后台可视化录入）与前端核验接口。

== 说明 ==

后台新增「证书管理」菜单，像写文章一样录入证书：
标题填证书编号（如 SDVT-2026-0001），其余字段在「证书信息」面板填写。

前端核验接口（只按编号查单条，不返回全量名单）：
GET /wp-json/sudian/v1/cert?no=SDVT-2026-0001

返回示例：
{"found":true,"cert":{"no":"SDVT-2026-0001","name":"张伟","idcard":"320102********1234", ... }}

同一 IP 每分钟最多查询 12 次，超出返回 429。

后台「证书管理 → 最近查询」可查看最近 300 条查询记录（时间 / IP / 编号 / 命中与否）。

== 安装 ==

1. WordPress 后台 → 插件 → 安装插件 → 上传插件 → 选择 sudian-cert.zip → 立即安装
2. 启用插件
3. 左侧菜单出现「证书管理」，开始录入

== 更新日志 ==

= 1.0.0 =
* 首个版本：证书录入、编号单条查询接口、限流、查询日志