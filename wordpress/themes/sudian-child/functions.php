<?php
/**
 * 江苏苏电质量检测 · 子主题
 *
 * 设计说明：
 * - 页头 / 页脚 / 首页 / 新闻详情由本主题用代码输出；
 * - 其余页面（Elementor 搭建的内页）保留原内容，仅统一字体、配色与按钮样式；
 * - Astra 自带的页头页脚通过 CSS 隐藏，避免重复。
 *
 * @package Sudian
 */

defined( 'ABSPATH' ) || exit;

define( 'SUDIAN_VERSION', '1.13.4' );

require_once get_stylesheet_directory() . '/inc/config.php';
require_once get_stylesheet_directory() . '/inc/helpers.php';
require_once get_stylesheet_directory() . '/inc/header.php';
require_once get_stylesheet_directory() . '/inc/footer.php';
require_once get_stylesheet_directory() . '/inc/performance.php';

/**
 * 加载样式与脚本
 */
function sudian_assets() {
	$dir = get_stylesheet_directory();
	$uri = get_stylesheet_directory_uri();

	wp_enqueue_style(
		'sudian-theme',
		$uri . '/assets/css/theme.css',
		array(),
		file_exists( $dir . '/assets/css/theme.css' ) ? filemtime( $dir . '/assets/css/theme.css' ) : SUDIAN_VERSION
	);

	wp_enqueue_script(
		'sudian-theme',
		$uri . '/assets/js/theme.js',
		array(),
		file_exists( $dir . '/assets/js/theme.js' ) ? filemtime( $dir . '/assets/js/theme.js' ) : SUDIAN_VERSION,
		true
	);
}
add_action( 'wp_enqueue_scripts', 'sudian_assets', 99 );

/**
 * 输出自定义页头（Astra 页头已被 CSS 隐藏）
 */
add_action( 'wp_body_open', 'sudian_render_header', 5 );
add_action( 'astra_body_top', 'sudian_render_header', 5 );

/**
 * 输出自定义页脚
 */
add_action( 'wp_footer', 'sudian_render_footer', 5 );

/**
 * 给 body 打上模板标记，便于按页面类型调整样式
 *
 * @param array $classes 现有 class。
 * @return array
 */
function sudian_body_class( $classes ) {
	$classes[] = 'sudian-site';

	if ( is_front_page() ) {
		$classes[] = 'sudian-home';
	}

	if ( is_singular( 'post' ) ) {
		$classes[] = 'sudian-single';
	}

	if ( is_page( 'aboutus' ) ) {
		$classes[] = 'sudian-about';
	}

	if ( is_page() && ! is_page( 'aboutus' ) ) {
		$classes[] = 'sudian-page';
	}

	// 各内页单独标记，方便按页写样式
	$page_marks = array(
		43  => 'sudian-center',      // 检测中心
		41  => 'sudian-news-list',   // 新闻动态
		45  => 'sudian-contact',     // 联系我们
		849 => 'sudian-inquiry',     // 报告查询
	);
	foreach ( $page_marks as $mark_id => $mark_class ) {
		if ( is_page( $mark_id ) ) {
			$classes[] = $mark_class;
		}
	}

	return $classes;
}
add_filter( 'body_class', 'sudian_body_class' );

/**
 * 主导航：给含子菜单的项加 has-sub
 */
add_filter(
	'nav_menu_css_class',
	function ( $classes, $item ) {
		if ( in_array( 'menu-item-has-children', $classes, true ) ) {
			$classes[] = 'has-sub';
		}
		return $classes;
	},
	10,
	2
);

/**
 * 子菜单容器统一加 sub 类
 */
add_filter(
	'nav_menu_submenu_css_class',
	function ( $classes ) {
		$classes[] = 'sub';
		return $classes;
	}
);

/**
 * 首页由子主题接管，移除 Astra 页面标题（避免重复）
 */
add_filter(
	'astra_the_title_enabled',
	function ( $enabled ) {
		if ( is_front_page() ) {
			return false;
		}
		return $enabled;
	}
);
