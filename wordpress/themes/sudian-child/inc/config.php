<?php
/**
 * 站点内容配置
 *
 * 全站文案、图片、联系方式集中在这里，改文案不用动模板。
 * 图片可直接替换 assets/img/ 下的同名文件，或把 'img' 换成完整 URL。
 *
 * @package Sudian
 */

defined( 'ABSPATH' ) || exit;

/**
 * 站点配置数组
 *
 * @return array
 */
function sudian_config() {
	$uri = get_stylesheet_directory_uri() . '/assets/img/';

	$config = array(
		'brand'   => array(
			'name'    => '江苏苏电质量检测',
			'name_en' => 'JIANGSU SUDIAN QUALITY INSPECTION',
			'logo'    => $uri . 'logo-mark.png',
			'logo_light' => $uri . 'logo-mark-white.png',
		),

		'contact' => array(
			'phone'     => '0511-80859336',
			'phone_raw' => '051180859336',
			'email'     => 'service@jssdtc.com',
			'hours'     => '工作日 08:30 — 17:30',
			'address'   => '江苏省镇江新区港南路 300 号<br>中小企业园南园 18 号楼五层 501',
			'icp'       => '苏ICP备00000000号',
			'icp_url'   => 'https://beian.miit.gov.cn/',
		),

		'hero'    => array(
			'image'    => $uri . 'hero.webp',
			'kicker'   => 'TESTING · INSPECTION · TECHNICAL SERVICE',
			'title'    => '让每一份检测报告<br>都经得起复核',
			'sub'      => '专注电子电气、新能源、电力与材料领域的第三方检验检测机构，2026 年取得检验检测机构资质认定（CMA）。',
			'btn1'     => array( 'label' => '查看检测服务', 'url' => '#services' ),
			'btn2'     => array( 'label' => '索取检测方案', 'url' => '#contact' ),
			'btn3'     => array( 'label' => '在线询价', 'url' => '/index.php/%e6%a3%80%e6%b5%8b%e8%83%bd%e5%8a%9b%e6%9f%a5%e8%af%a2%e4%b8%8e%e5%9c%a8%e7%ba%bf/' ),
			'stats'    => array(
				array( 'num' => 'CMA', 'label' => '检验检测机构资质认定' ),
				array( 'num' => '2021', 'label' => '公司成立年份' ),
				array( 'num' => '10+', 'label' => '专业技术团队' ),
				array( 'num' => '6', 'label' => '核心检测领域' ),
			),
		),

		'why'     => array(
			'title' => '以专业与诚信<br>为产品质量背书',
			'desc'  => '独立、科学、可追溯，是我们对每一份报告的基本要求。从委托受理到报告出具，全流程留痕，数据可复核。',
			'items' => array(
				array(
					'icon'  => 'shield',
					'title' => '行为公正',
					'text'  => '保护委托方的所有权，独立、诚实地开展检验检测工作，不受商业与行政因素干扰。',
				),
				array(
					'icon'  => 'flask',
					'title' => '方法科学',
					'text'  => '采用现行有效、委托方认可的检验检测方法，按标准作业，结果可复现、可追溯。',
				),
				array(
					'icon'  => 'target',
					'title' => '非标定制',
					'text'  => '针对不同行业与产品的特殊需求，提供量身定制的检测方案与一站式技术服务。',
				),
				array(
					'icon'  => 'clock',
					'title' => '服务规范',
					'text'  => '想用户所想，效率优先；持续跟踪检测新技术与新趋势，不断改进检测能力。',
				),
			),
		),

		'about'   => array(
			'image' => $uri . 'about.webp',
			'badge' => array( 'num' => '2021', 'text' => '公司初创于<br>江苏镇江新区' ),
			'title' => '江苏苏电质量检测有限公司',
			'paras' => array(
				'公司初创于 2021 年，位于江苏省镇江新区，是一家专业第三方检验检测机构，专注电子电气、新能源、电力及材料领域的质量检测与技术服务。',
				'公司秉承“科学、公正、高效、创新”的质量方针，以完整的设备配置、规范的作业流程和稳定的技术团队，为客户提供权威、可信的检测解决方案。',
			),
			'stats' => array(
				array( 'num' => '5+', 'label' => '行业服务经验（年）' ),
				array( 'num' => '10+', 'label' => '专业技术人员' ),
				array( 'num' => '6', 'label' => '核心检测领域' ),
			),
			'link'  => array( 'label' => '了解我们的检测能力', 'url' => '#contact' ),
		),

		'services' => array(
			'title' => '检测服务',
			'desc'  => '覆盖电缆桥架、光伏支架、安全工器具、金属/非金属材料、低压成套开关柜与环境试验六大板块，可按标准委托，也可按项目需求定制方案。',
			'items' => array(
				array(
					'title' => '电缆桥架',
					'desc'  => '载荷性能、防腐镀层与结构尺寸检测',
					'img'   => $uri . 'svc-tray.webp?v=' . SUDIAN_VERSION,
					'url'   => home_url( '/index.php/qiaojialei/' ),
				),
				array(
					'title' => '光伏支架',
					'desc'  => '构件强度、镀层厚度与耐候性能测试',
					'img'   => $uri . 'svc-pv.webp?v=' . SUDIAN_VERSION,
					'url'   => home_url( '/index.php/gaungfuzhijia/' ),
				),
				array(
					'title' => '安全工器具',
					'desc'  => '绝缘耐压、机械拉力与预防性试验',
					'img'   => $uri . 'svc-tool.webp?v=' . SUDIAN_VERSION,
					'url'   => home_url( '/index.php/anquangongqiju/' ),
				),
				array(
					'title' => '金属与非金属材料',
					'desc'  => '力学性能、成分分析与金相组织检验',
					'img'   => $uri . 'svc-metal.webp?v=' . SUDIAN_VERSION,
					'url'   => home_url( '/index.php/jinshuyufeijinshu/' ),
				),
				array(
					'title' => '低压成套开关柜',
					'desc'  => '成套设备与空壳体的电气间隙、防护等级、防腐及耐压检测',
					'img'   => $uri . 'svc-switchgear.webp?v=' . SUDIAN_VERSION,
					'url'   => home_url( '/index.php/low-voltage-switchgear/' ),
				),
				array(
					'title' => '环境试验',
					'desc'  => '高低温、恒定/交变湿热与盐雾等可靠性环境试验',
					'img'   => $uri . 'svc-environment.webp?v=' . SUDIAN_VERSION,
					'url'   => home_url( '/index.php/environmental-test/' ),
				),
			),
		),

		'qual'    => array(
			'title' => '2026 年 5 月<br>通过检验检测机构<br>资质认定（CMA）',
			'text'  => '经江苏省市场监督管理局严格审查，公司正式取得检验检测机构资质认定证书。资质能力范围内的检测报告，可用于产品质量评价、成果鉴定与社会公证。',
			'btn'   => array( 'label' => '查看资质范围', 'url' => '#contact' ),
			'items' => array(
				array( 'title' => '报告具法律效力', 'text' => '资质认定范围内出具的报告，可作为公证、仲裁与监督抽查的依据。' ),
				array( 'title' => '全流程可追溯', 'text' => '委托受理、样品管理、原始记录到报告归档，环节留痕、可复核。' ),
				array( 'title' => '一对一技术对接', 'text' => '由项目工程师直接对接，明确标准、周期与样品要求，减少返工。' ),
			),
		),

		'news'    => array(
			'title' => '新闻中心',
			'desc'  => '公司动态、能力建设与检测技术分享。',
		),

		/* 「关于我们」页面（page-aboutus.php）内容，文字与原页面完全一致 */
		'about_page' => array(
			'hero'    => array(
				'image'    => $uri . 'about-hero.webp',
				'title'    => '关于我们',
				'title_en' => 'ABOUT US',
			),
			'intro'   => array(
				'image' => $uri . 'about-intro.webp',
				'title' => '江苏苏电质量检测有限公司',
				'sub'   => '第三方检测机构 | 电子电气 · 新能源 · 电力 · 材料',
				'text'  => '公司初创于2021年，坐落于江苏省镇江市新区。作为一家高起点、专业化的第三方检测机构，我们自成立之初便聚焦于电子电气、新能源、电力及材料等关键领域，致力于为产业链上下游客户提供权威、可靠的检测与技术支撑服务。依托新区产业集聚优势与成熟的配套资源，我们搭建了符合国际标准的质量检测平台。服务范围涵盖产品性能测试、可靠性验证、材料分析、失效诊断等环节，能够精准对接企业在研发、生产及质量控制中的多样化需求。',
			),
			'culture' => array(
				'title'  => '企业文化',
				'slogan' => '行为公正 · 方法科学 · 数据准确 · 服务规范',
				'items'  => array(
					array( 'icon' => 'shield', 'title' => '行为公正', 'text' => '保护委托方的所有权，独立、诚实地开展检验检测工作。' ),
					array( 'icon' => 'flask', 'title' => '方法科学', 'text' => '采用现行有效、委托方认可的检验检测方法。' ),
					array( 'icon' => 'target', 'title' => '数据准确', 'text' => '严格检验检测程序，控制检验检测过程。' ),
					array( 'icon' => 'clock', 'title' => '服务规范', 'text' => '想用户所想，提高工作效率，不拖拉不怠慢，与时俱进，跟踪检测新技术、新潮流，不断改进提高。' ),
				),
			),
			'certs'   => array(
				'title' => '荣誉资质',
				'items' => array(
					array( 'name' => 'CMA资质认定证书', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/检验检测机构资质认定证书-纸质扫描版_01-2.webp' ),
					array( 'name' => '镀锌层镀层量测量审核', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/镀锌层镀层量GB-T-1839-2025测量审核结果证书_01.webp' ),
					array( 'name' => '灼热丝试验测量审核', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/灼热丝试验GB-T-5169.13-2024测量审核结果证书_03.webp' ),
					array( 'name' => '划格试验测量审核', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/色漆和清漆-划格试验附着力GB-T-9286-2021测量审核结果证书_01.webp' ),
					array( 'name' => '低温试验能力验证', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/低温试验GB-T-2423.1-2008能力验证结果通知单_011.webp' ),
					array( 'name' => '恒定湿热能力验证', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/恒定湿热GB-T-2423.3-2016能力验证结果通知单_01.webp' ),
					array( 'name' => '电气间隙和爬电距离测量审核', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/电气间隙爬电距离GB-T-7251.1-2023测量审核结果通知单_01.webp' ),
					array( 'name' => '电气强度测量审核', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/电气强度GB-T-7251.1-2023测量审核结果通知单_01.webp' ),
					array( 'name' => '球压试验能力验证', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/球压试验GB-T-5169.21-2017能力验证计划结果通知单_01.webp' ),
					array( 'name' => '接地电阻能力验证', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/接地电阻GB-T-21762-2008能力验证计划结果通知单_01.webp' ),
					array( 'name' => '中性盐雾试验测量审核', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/盐雾试验GB-T-10125-2021测量审核结果证书_01.webp' ),
					array( 'name' => '实用新型专利证书', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/ScreenShot_2026-11-25_111420_276.webp' ),
					array( 'name' => '商标', 'img' => 'https://jssdtc.com/wp-content/uploads/2026/11/ScreenShot_2026-11-25_111837_515.webp' ),
				),
			),
		),

		'cta'     => array(
			'title' => '需要我们为您<br>出具检测方案？',
			'text'  => '告诉我们产品类型、执行标准与交付时间，我们会在 1 个工作日内回复检测方案与报价。',
		),

		/*
		 * 内页头部：按页面 slug 配英文小标
		 * 没有配到的页面，英文小标自动用 brand.sub_en
		 * 想给某个内页换头图：后台「页面」里给它设一张特色图即可，不设就走统一深色底
		 */
		'pages_meta' => array(
			'report-center'    => array( 'en' => 'TEST CENTER' ),
			'qiaojialei'       => array( 'en' => 'CABLE TRAY & TRUNKING' ),
			'gaungfuzhijia'    => array( 'en' => 'PV MOUNTING SYSTEM' ),
			'anquangongqiju'   => array( 'en' => 'SAFETY TOOLS' ),
			'jinshuyufeijinshu'=> array( 'en' => 'METAL & MATERIALS' ),
			'low-voltage-switchgear' => array( 'en' => 'LOW-VOLTAGE SWITCHGEAR' ),
			'environmental-test'    => array( 'en' => 'ENVIRONMENTAL TESTING' ),
			'news'             => array( 'en' => 'NEWS' ),
			'contact'          => array( 'en' => 'CONTACT' ),
			'联系我们'           => array( 'en' => 'CONTACT' ),
			'reportinquiry'    => array( 'en' => 'REPORT INQUIRY' ),
		),

		'footer'  => array(
			'intro' => '第三方检验检测机构，专注电子电气、新能源、电力及材料领域的质量检测与技术服务。',
			'service_links' => array(
				array( 'label' => '电缆桥架', 'url' => home_url( '/index.php/qiaojialei/' ) ),
				array( 'label' => '光伏支架', 'url' => home_url( '/index.php/gaungfuzhijia/' ) ),
				array( 'label' => '安全工器具', 'url' => home_url( '/index.php/anquangongqiju/' ) ),
				array( 'label' => '金属与非金属材料', 'url' => home_url( '/index.php/jinshuyufeijinshu/' ) ),
				array( 'label' => '低压成套开关柜', 'url' => home_url( '/index.php/low-voltage-switchgear/' ) ),
				array( 'label' => '环境试验', 'url' => home_url( '/index.php/environmental-test/' ) ),
			),
			'about_links'   => array(
				array( 'label' => '公司简介', 'url' => home_url( '/index.php/aboutus/' ) ),
				array( 'label' => '资质能力', 'url' => home_url( '/#qual' ) ),
				array( 'label' => '新闻中心', 'url' => home_url( '/index.php/news/' ) ),
				array( 'label' => '联系我们', 'url' => home_url( '/index.php/%e8%81%94%e7%b3%bb%e6%88%91%e4%bb%ac/' ) ),
			),
		),
	);

	return apply_filters( 'sudian_config', $config );
}

/**
 * 主导航默认结构（未在后台指定菜单时使用）
 *
 * @return array
 */
function sudian_default_menu() {
	return array(
		array( 'label' => '首页', 'url' => home_url( '/' ) ),
		array( 'label' => '关于我们', 'url' => home_url( '/index.php/aboutus/' ) ),
		array(
			'label' => '检测服务',
			'url'   => home_url( '/index.php/report-center/' ),
			'children' => array(
				array( 'label' => '电缆桥架', 'url' => home_url( '/index.php/qiaojialei/' ) ),
				array( 'label' => '光伏支架', 'url' => home_url( '/index.php/gaungfuzhijia/' ) ),
				array( 'label' => '安全工器具', 'url' => home_url( '/index.php/anquangongqiju/' ) ),
				array( 'label' => '金属与非金属材料', 'url' => home_url( '/index.php/jinshuyufeijinshu/' ) ),
				array( 'label' => '低压成套开关柜', 'url' => home_url( '/index.php/low-voltage-switchgear/' ) ),
				array( 'label' => '环境试验', 'url' => home_url( '/index.php/environmental-test/' ) ),
			),
		),
		array( 'label' => '资质能力', 'url' => home_url( '/#qual' ) ),
		array( 'label' => '新闻中心', 'url' => home_url( '/index.php/news/' ) ),
		array( 'label' => '联系我们', 'url' => home_url( '/index.php/%e8%81%94%e7%b3%bb%e6%88%91%e4%bb%ac/' ) ),
	);
}