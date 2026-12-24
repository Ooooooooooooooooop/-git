<?php
/**
 * 模板辅助函数
 *
 * @package Sudian
 */

defined( 'ABSPATH' ) || exit;

/**
 * 读取配置项，支持 a.b.c 形式
 *
 * @param string $path    配置路径。
 * @param mixed  $default 默认值。
 * @return mixed
 */
function sudian_cfg( $path, $default = '' ) {
	$config = sudian_config();
	$keys   = explode( '.', $path );

	foreach ( $keys as $key ) {
		if ( ! is_array( $config ) || ! isset( $config[ $key ] ) ) {
			return $default;
		}
		$config = $config[ $key ];
	}

	return $config;
}

/**
 * 站点内锚点：首页内直接跳转，其他页面跳回首页对应区块
 *
 * @param string $id 区块 ID。
 * @return string
 */
function sudian_anchor( $id ) {
	$id = trim( (string) $id );

	// 绝对地址 / 站内路径原样返回。
	if ( preg_match( '#^(https?://|//|/)#i', $id ) ) {
		return $id;
	}

	$id = ltrim( $id, '#' );

	if ( is_front_page() ) {
		return '#' . $id;
	}

	return home_url( '/#' . $id );
}

/**
 * 主题内置图标（线性风格，stroke 继承 currentColor）
 *
 * @param string $name 图标名。
 * @return string
 */
function sudian_icon( $name ) {
	$icons = array(
		'shield' => '<path d="M24 6 8 12v11c0 10 6.8 16.7 16 19 9.2-2.3 16-9 16-19V12L24 6Z"/><path d="m17 24 5 5 10-10"/>',
		'flask'  => '<path d="M20 8h8v6l10 24a4 4 0 0 1-3.7 5.6H13.7A4 4 0 0 1 10 38l10-24V8Z"/><path d="M15 30h18M18 14h12"/>',
		'target' => '<path d="M24 6v6M24 36v6M6 24h6M36 24h6"/><circle cx="24" cy="24" r="10"/><path d="M24 20v8M20 24h8"/>',
		'clock'  => '<circle cx="24" cy="24" r="17"/><path d="M24 14v10l7 4"/>',
		'phone'  => '<path d="M6.6 10.8c1.2 2.4 3.2 4.4 5.6 5.6l1.9-1.9c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.5.6.6 0 1 .4 1 1V19c0 .6-.4 1-1 1-8.3 0-15-6.7-15-15 0-.6.4-1 1-1h3.1c.6 0 1 .4 1 1 0 1.2.2 2.4.6 3.5.1.4 0 .8-.2 1l-1.9 2Z"/>',
		'mail'   => '<path d="M5 8h38v32H5z"/><path d="m5 10 19 14 19-14"/>',
		'pin'    => '<path d="M24 44s14-12.6 14-24A14 14 0 0 0 10 20c0 11.4 14 24 14 24Z"/><circle cx="24" cy="19" r="5"/>',
	);

	$path = isset( $icons[ $name ] ) ? $icons[ $name ] : $icons['shield'];

	return '<svg class="ico why-ico" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' . $path . '</svg>';
}

/**
 * 截取纯文本摘要
 *
 * @param int $length 字数。
 * @return string
 */
function sudian_excerpt( $length = 110 ) {
	$text = get_the_excerpt();
	$text = wp_strip_all_tags( $text );
	$text = trim( preg_replace( '/\s+/u', ' ', $text ) );

	if ( mb_strlen( $text, 'UTF-8' ) > $length ) {
		$text = mb_substr( $text, 0, $length, 'UTF-8' ) . '…';
	}

	return $text;
}

/**
 * 新闻详情页面包屑
 *
 * @return string
 */
function sudian_breadcrumb() {
	$news_url = home_url( '/index.php/news/' );

	$html  = '<nav class="crumb" aria-label="面包屑">';
	$html .= '<a href="' . esc_url( home_url( '/' ) ) . '">首页</a>';
	$html .= '<span>/</span>';
	$html .= '<a href="' . esc_url( $news_url ) . '">新闻中心</a>';
	$html .= '<span>/</span>';
	$html .= '<em>正文</em>';
	$html .= '</nav>';

	return $html;
}