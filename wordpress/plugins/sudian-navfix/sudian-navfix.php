<?php
/**
 * Plugin Name: 苏电导航样式补丁
 * Description: 为自定义 header 主导航补充二级下拉面板样式（细线、无阴影、品牌蓝），并收紧桌面导航间距。
 * Version: 1.0.0
 * Author: 江苏苏电质量检测
 */

if ( ! defined( 'ABSPATH' ) ) { exit; }

add_action( 'wp_head', 'sudian_navfix_css', 20 );
function sudian_navfix_css() {
	$css  = '/* 苏电导航补丁 v1.0.0 */' . "\n";
	$css .= '.site-header .nav>ul>li{position:relative}' . "\n";
	$css .= '.site-header .nav ul ul{position:absolute;top:100%;left:50%;transform:translateX(-50%);min-width:152px;margin:0;padding:6px 0;list-style:none;background:#fff;border:1px solid #E7EBF0;box-shadow:none;display:none;z-index:99}' . "\n";
	$css .= '.site-header .nav ul ul li{display:block;float:none;margin:0}' . "\n";
	$css .= '.site-header .nav ul ul a{display:block;padding:9px 18px;font-size:14px;line-height:1.5;white-space:nowrap;color:#0E1A2B}' . "\n";
	$css .= '.site-header .nav ul ul a:hover{color:#1367D6;background:#F5F7FA}' . "\n";
	$css .= '@media (min-width:1081px){' . "\n";
	$css .= '.site-header .nav>ul>li:hover>ul{display:block}' . "\n";
	$css .= '.site-header .nav>ul{gap:clamp(14px,1.6vw,30px)!important}' . "\n";
	$css .= '}' . "\n";
	$css .= '@media (min-width:1081px) and (max-width:1279px){' . "\n";
	$css .= '.site-header .nav>ul{gap:10px!important}' . "\n";
	$css .= '.site-header .nav>ul>li>a{font-size:14px!important;padding-left:0!important;padding-right:0!important}' . "\n";
	$css .= '}' . "\n";
	$css .= '@media (max-width:1080px){' . "\n";
	$css .= '.site-header .nav ul ul{position:static;transform:none;display:block;border:0;padding:0 0 0 14px;min-width:0}' . "\n";
	$css .= '.site-header .nav ul ul a{padding:8px 0;color:inherit}' . "\n";
	$css .= '}' . "\n";
	echo '<style id="sudian-navfix">' . "\n" . $css . '</style>' . "\n";
}