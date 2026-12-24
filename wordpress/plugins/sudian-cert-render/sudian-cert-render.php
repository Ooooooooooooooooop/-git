<?php
/**
 * Plugin Name: 苏电证书查询页渲染
 * Description: 让「职业培训合格证书查询」页面输出插件内的原始 HTML（页面正文只存占位标记），避免 WordPress 文本过滤破坏样式与脚本。
 * Version: 1.1.0
 * Author: 江苏苏电质量检测有限公司
 * License: GPL-2.0-or-later
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'SUDIAN_CERT_RENDER_VER', '1.1.0' );
define( 'SUDIAN_CERT_RENDER_SLUG', 'cert-query' );
define( 'SUDIAN_CERT_RENDER_MARK', 'SUDIAN_CERT_QUERY' );

/**
 * 读取页面 HTML。
 */
function sudian_render_html() {
	static $html = null;
	if ( null !== $html ) {
		return $html;
	}
	$file = plugin_dir_path( __FILE__ ) . 'cert-query.html';
	$html = file_exists( $file ) ? file_get_contents( $file ) : '';
	return $html;
}

/**
 * 当前页是否为证书查询页。
 */
function sudian_render_is_target() {
	if ( is_admin() ) {
		return false;
	}
	$page = get_page_by_path( SUDIAN_CERT_RENDER_SLUG, OBJECT, 'page' );
	return ( $page && is_page( $page->ID ) );
}

/**
 * 用原始 HTML 替换占位标记（优先级 9999，晚于 wpautop / wptexturize / convert_chars）。
 */
function sudian_render_content( $content ) {
	if ( false === strpos( $content, SUDIAN_CERT_RENDER_MARK ) ) {
		return $content;
	}
	$html = sudian_render_html();
	if ( '' === $html ) {
		return $content;
	}
	// 清掉 wpautop 包上的 <p> 与残留注释标记
	$content = preg_replace( '#<p>\s*<!--\s*' . SUDIAN_CERT_RENDER_MARK . '\s*-->\s*</p>#i', SUDIAN_CERT_RENDER_MARK, $content );
	$content = str_replace( '<!--' . SUDIAN_CERT_RENDER_MARK . '-->', SUDIAN_CERT_RENDER_MARK, $content );
	return str_replace( SUDIAN_CERT_RENDER_MARK, $html, $content );
}
add_filter( 'the_content', 'sudian_render_content', 9999 );

/**
 * 该页关闭 wpautop。
 */
function sudian_render_no_wpautop() {
	if ( sudian_render_is_target() ) {
		remove_filter( 'the_content', 'wpautop', 10 );
	}
}
add_action( 'wp', 'sudian_render_no_wpautop' );

/**
 * 把页面正文改成占位标记（只需一次）。
 */
function sudian_render_prepare_page() {
	if ( ! current_user_can( 'edit_pages' ) ) {
		return;
	}
	$page = get_page_by_path( SUDIAN_CERT_RENDER_SLUG, OBJECT, 'page' );
	if ( ! $page ) {
		return;
	}
	if ( get_option( 'sudian_render_ver' ) === SUDIAN_CERT_RENDER_VER ) {
		return;
	}
	$content = (string) $page->post_content;
	if ( false === strpos( $content, SUDIAN_CERT_RENDER_MARK ) || strlen( $content ) > 2000 ) {
		wp_update_post(
			array(
				'ID'           => $page->ID,
				'post_content' => '<!--' . SUDIAN_CERT_RENDER_MARK . '-->',
			)
		);
	}
	update_post_meta( $page->ID, 'site-content-layout', 'page-builder' );
	update_post_meta( $page->ID, 'site-sidebar-layout', 'no-sidebar' );
	update_option( 'sudian_render_ver', SUDIAN_CERT_RENDER_VER );

	if ( function_exists( 'wp_cache_clean_cache' ) ) {
		global $file_prefix;
		wp_cache_clean_cache( $file_prefix, true );
	}
}
register_activation_hook( __FILE__, 'sudian_render_prepare_page' );
add_action( 'admin_init', 'sudian_render_prepare_page' );

/**
 * 后台提示。
 */
function sudian_render_notice() {
	$page = get_page_by_path( SUDIAN_CERT_RENDER_SLUG, OBJECT, 'page' );
	if ( ! $page ) {
		return;
	}
	echo '<div class="notice notice-success is-dismissible"><p><strong>证书查询页：</strong> <a href="' . esc_url( get_permalink( $page->ID ) ) . '" target="_blank">' . esc_html( get_permalink( $page->ID ) ) . '</a>　证书数据在「证书管理」中录入。</p></div>';
}
add_action( 'admin_notices', 'sudian_render_notice' );
