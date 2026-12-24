<?php
/**
 * Plugin Name: 苏电证书查询页
 * Description: 一键创建/更新「职业培训合格证书查询」页面。页面正文只存占位标记，HTML 由过滤器原样注入，避免 WordPress 文本过滤破坏脚本。
 * Version: 1.0.5
 * Author: 江苏苏电质量检测有限公司
 * License: GPL-2.0-or-later
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'SUDIAN_CERT_PAGE_VER', '1.0.5' );
define( 'SUDIAN_CERT_PAGE_SLUG', 'cert-query' );
define( 'SUDIAN_CERT_PAGE_MARK', '<!--SUDIAN_CERT_QUERY-->' );

/**
 * 读取插件内的页面 HTML。
 */
function sudian_cert_page_html() {
	static $html = null;
	if ( null !== $html ) {
		return $html;
	}
	$file = plugin_dir_path( __FILE__ ) . 'cert-query.html';
	if ( ! file_exists( $file ) ) {
		$html = '';
		return $html;
	}
	$raw  = file_get_contents( $file );
	$html = ( false === $raw ) ? '' : $raw;
	return $html;
}

/**
 * 判断当前请求是否为证书查询页。
 */
function sudian_cert_is_target_page() {
	if ( is_admin() ) {
		return false;
	}
	$page = get_page_by_path( SUDIAN_CERT_PAGE_SLUG, OBJECT, 'page' );
	return ( $page && is_page( $page->ID ) );
}

/**
 * 用原始 HTML 替换正文占位标记（优先级 9999，晚于 wpautop / wptexturize / convert_chars）。
 */
function sudian_cert_page_render( $content ) {
	if ( false === strpos( $content, 'SUDIAN_CERT_QUERY' ) ) {
		return $content;
	}
	$html = sudian_cert_page_html();
	if ( '' === $html ) {
		return $content;
	}
	// 先去掉 wpautop 可能包上的 <p>
	$content = preg_replace( '#<p>\s*<!--SUDIAN_CERT_QUERY-->\s*</p>#i', SUDIAN_CERT_PAGE_MARK, $content );
	return str_replace( SUDIAN_CERT_PAGE_MARK, $html, $content );
}
add_filter( 'the_content', 'sudian_cert_page_render', 9999 );

/**
 * 该页关闭 wpautop，避免多余空段落。
 */
function sudian_cert_page_disable_wpautop() {
	if ( sudian_cert_is_target_page() ) {
		remove_filter( 'the_content', 'wpautop' );
	}
}
add_action( 'wp', 'sudian_cert_page_disable_wpautop' );

/**
 * 创建或更新页面（正文只写占位标记）。
 */
function sudian_cert_page_ensure() {
	if ( ! current_user_can( 'edit_pages' ) ) {
		return;
	}

	$page = get_page_by_path( SUDIAN_CERT_PAGE_SLUG, OBJECT, 'page' );
	if ( $page && get_post_meta( $page->ID, '_sudian_cert_page_ver', true ) === SUDIAN_CERT_PAGE_VER ) {
		return;
	}

	$args = array(
		'post_title'   => '职业培训合格证书查询',
		'post_name'    => SUDIAN_CERT_PAGE_SLUG,
		'post_content' => SUDIAN_CERT_PAGE_MARK,
		'post_status'  => 'publish',
		'post_type'    => 'page',
	);

	if ( $page ) {
		$args['ID'] = $page->ID;
		$page_id    = wp_update_post( $args, true );
	} else {
		$page_id = wp_insert_post( $args, true );
	}

	if ( is_wp_error( $page_id ) || ! $page_id ) {
		return;
	}

	update_post_meta( $page_id, 'site-content-layout', 'page-builder' );
	update_post_meta( $page_id, 'site-sidebar-layout', 'no-sidebar' );
	update_post_meta( $page_id, '_sudian_cert_page_ver', SUDIAN_CERT_PAGE_VER );

	if ( function_exists( 'wp_cache_clean_cache' ) ) {
		global $file_prefix;
		wp_cache_clean_cache( $file_prefix, true );
	}
	if ( function_exists( 'rocket_clean_domain' ) ) {
		rocket_clean_domain();
	}
	if ( function_exists( 'w3tc_flush_all' ) ) {
		w3tc_flush_all();
	}
	do_action( 'litespeed_purge_all' );
}
register_activation_hook( __FILE__, 'sudian_cert_page_ensure' );
add_action( 'admin_init', 'sudian_cert_page_ensure' );

/**
 * 后台提示页面地址。
 */
function sudian_cert_page_notice() {
	$page = get_page_by_path( SUDIAN_CERT_PAGE_SLUG, OBJECT, 'page' );
	if ( ! $page ) {
		return;
	}
	$url = get_permalink( $page->ID );
	echo '<div class="notice notice-success is-dismissible"><p><strong>证书查询页已就绪：</strong> <a href="' . esc_url( $url ) . '" target="_blank">' . esc_html( $url ) . '</a>　（证书数据在左侧菜单「证书管理」里录入）</p></div>';
}
add_action( 'admin_notices', 'sudian_cert_page_notice' );
