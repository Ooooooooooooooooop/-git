<?php
/**
 * 性能优化
 *
 * 站点慢的两个真实原因（2026-12 实测）：
 *   1) 内页产品图是 2048×2048 的 PNG，单张 3~4MB，一页要下 20MB+；
 *   2) Elementor 默认从 fonts.googleapis.com 拉 Roboto / Roboto Slab 全字重，
 *      国内访问 fonts.gstatic.com 每个文件 3 秒起，中文字体根本用不到它。
 *
 * 本文件只处理"能靠代码解决"的部分；图片体积靠替换 uploads 里的原图（见部署说明）。
 * 每一条都独立成段，不想要哪一条，把对应 add_action / add_filter 注释掉即可。
 *
 * @package Sudian
 */

defined( 'ABSPATH' ) || exit;

/* ---------------------------------------------------------
 * 1. 停掉 Elementor 的 Google Fonts 外链
 * --------------------------------------------------------- */
add_filter( 'elementor/frontend/print_google_fonts', '__return_false' );

/* ---------------------------------------------------------
 * 2. 前台用不到的 WordPress 默认样式
 *    wp-block-library：站点所有页面都是 Elementor，没有古腾堡块
 *    global-styles / classic-theme-styles：WP 6.x 的冗余输出
 * --------------------------------------------------------- */
add_action(
	'wp_enqueue_scripts',
	function () {
		if ( is_admin() ) {
			return;
		}
		$handles = array(
			'wp-block-library',
			'wp-block-library-theme',
			'classic-theme-styles',
			'global-styles',
		);
		foreach ( $handles as $handle ) {
			wp_dequeue_style( $handle );
		}
	},
	100
);

/* ---------------------------------------------------------
 * 3. 去掉 emoji 脚本（每个页面少一次请求和一段 JS）
 * --------------------------------------------------------- */
remove_action( 'wp_head', 'print_emoji_detection_script', 7 );
remove_action( 'wp_print_styles', 'print_emoji_styles' );
remove_action( 'admin_print_scripts', 'print_emoji_detection_script' );
remove_action( 'admin_print_styles', 'print_emoji_styles' );
add_filter( 'emoji_svg_url', '__return_false' );

/* ---------------------------------------------------------
 * 4. 移除 jQuery Migrate（只在极老的插件里才需要）
 * --------------------------------------------------------- */
add_action(
	'wp_default_scripts',
	function ( $scripts ) {
		if ( is_admin() || empty( $scripts->registered['jquery'] ) ) {
			return;
		}
		$scripts->registered['jquery']->deps = array_diff(
			$scripts->registered['jquery']->deps,
			array( 'jquery-migrate' )
		);
	}
);

/* ---------------------------------------------------------
 * 5. 清理 head 里的无用标签
 * --------------------------------------------------------- */
remove_action( 'wp_head', 'rsd_link' );
remove_action( 'wp_head', 'wlwmanifest_link' );
remove_action( 'wp_head', 'wp_generator' );
remove_action( 'wp_head', 'wp_shortlink_wp_head' );

/* ---------------------------------------------------------
 * 6. 图片兜底：补 loading / decoding
 *    Smush 已经在做懒加载，这里只处理它漏掉的 <img>
 * --------------------------------------------------------- */
add_filter(
	'the_content',
	function ( $content ) {
		if ( is_admin() || empty( $content ) || false === strpos( $content, '<img' ) ) {
			return $content;
		}
		return preg_replace_callback(
			'/<img\b[^>]*>/i',
			function ( $m ) {
				$img = $m[0];
				if ( false === stripos( $img, 'loading=' ) ) {
					$img = preg_replace( '/^<img/i', '<img loading="lazy"', $img );
				}
				if ( false === stripos( $img, 'decoding=' ) ) {
					$img = preg_replace( '/^<img/i', '<img decoding="async"', $img );
				}
				return $img;
			},
			$content
		);
	},
	99
);

/* ---------------------------------------------------------
 * 7. Heartbeat 降频（后台轮询从 15s 改成 60s）
 * --------------------------------------------------------- */
add_filter(
	'heartbeat_settings',
	function ( $settings ) {
		$settings['interval'] = 60;
		return $settings;
	}
);

/* ---------------------------------------------------------
 * 8. 页面模板接管：所有「页面」走 page.php（关于我们另有模板）
 * --------------------------------------------------------- */
add_filter(
	'template_include',
	function ( $template ) {
		if ( is_admin() || is_front_page() ) {
			return $template;
		}
		if ( is_page() && ! is_page( 'aboutus' ) ) {
			$page_id = get_queried_object_id();
			$slug    = sanitize_file_name( (string) get_post_field( 'post_name', $page_id ) );

			/**
			 * 页面自己在「页面属性 → 模板」里选了模板的，尊重它，不要接管。
			 *
			 * 报告查询结果页（ID 854）就是这种：它的 post_content 是空的，
			 * 内容全部由 page-report-query.php 现算现输出（读 GET 参数查报告）。
			 * 一旦被 page.php 接管，the_content() 是空，中间就一片白。
			 */
			$page_tpl   = (string) get_page_template_slug( $page_id );
			$keep_tpls  = array( 'page-report-query.php' );
			if ( '' !== $page_tpl && in_array( $page_tpl, $keep_tpls, true ) ) {
				return $template;
			}

			// 有专属模板就用专属模板（page-{slug}.php），没有才用通用 page.php。
			$specific = get_stylesheet_directory() . '/page-' . $slug . '.php';
			if ( $slug && file_exists( $specific ) ) {
				return $specific;
			}

			$custom = get_stylesheet_directory() . '/page.php';
			if ( file_exists( $custom ) ) {
				return $custom;
			}
		}
		return $template;
	},
	99
);
/* ---------------------------------------------------------
 * 9. 干掉 Astra 那张已经不存在的大背景图（2026-12 追加）
 *
 *    Astra 在自定义器里存了一张 3.9MB 的 PNG 当全站背景，URL 还是 http:// 开头，
 *    而文件在 uploads 里已经 404。页面里这段 CSS 有 12 处引用它，浏览器会去请求，
 *    实测一次 http 请求要 10 秒，整页就被它拖住。
 *
 *    这里把 CSS 里指向该图的 url(...) 统一换成 1×1 透明图，
 *    声明语法不破坏，也不会再产生任何外部请求。
 * --------------------------------------------------------- */
add_action(
	'template_redirect',
	function () {
		if ( is_admin() || is_feed() || wp_doing_ajax() || is_customize_preview() ) {
			return;
		}
		ob_start(
			function ( $html ) {
				// 只处理 HTML 输出，PDF / JSON / 下载一律放过。
				$ctype = '';
				foreach ( headers_list() as $header ) {
					if ( 0 === stripos( $header, 'content-type:' ) ) {
						$ctype = $header;
					}
				}
				if ( '' !== $ctype && false === stripos( $ctype, 'text/html' ) ) {
					return $html;
				}
				if ( ! is_string( $html ) || '' === $html ) {
					return $html;
				}

				// 用字面量替换，不用正则：正则遇到非法 UTF-8 会返回 null，整页就白了。
				$blank   = 'url(data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7)';
				$targets = array(
					'http://jssdtc.com/wp-content/uploads/2026/06/电气检测图片生成-2-scaled.png',
					'https://jssdtc.com/wp-content/uploads/2026/06/电气检测图片生成-2-scaled.png',
					'//jssdtc.com/wp-content/uploads/2026/06/电气检测图片生成-2-scaled.png',
					'http://jssdtc.com/wp-content/uploads/2026/06/%E7%94%B5%E6%B0%94%E6%A3%80%E6%B5%8B%E5%9B%BE%E7%89%87%E7%94%9F%E6%88%90-2-scaled.png',
					'https://jssdtc.com/wp-content/uploads/2026/06/%E7%94%B5%E6%B0%94%E6%A3%80%E6%B5%8B%E5%9B%BE%E7%89%87%E7%94%9F%E6%88%90-2-scaled.png',
				);
				$replaced = str_replace( $targets, $blank, $html );

				return is_string( $replaced ) ? $replaced : $html;
			}
		);
	},
	1
);

/* ---------------------------------------------------------
 * 10. 自绘页面不加载 Elementor / wp-data-access / Astra Addon
 *
 *     首页、关于我们、检测中心这三页的内容完全由主题模板输出，
 *     页面里一个 Elementor 元素都没有（2026-12 实测 class="elementor 出现 0 次），
 *     Elementor 的脚本和 CSS 属于纯浪费。
 *     这三页卸载掉，其余页面（仍在用 Elementor 内容）不受影响。
 * --------------------------------------------------------- */
add_action(
	'wp_enqueue_scripts',
	function () {
		if ( is_admin() ) {
			return;
		}
		$own_pages = is_front_page() || is_page( array( 'aboutus', 'report-center' ) );
		if ( ! $own_pages ) {
			return;
		}

		global $wp_styles, $wp_scripts;
		$prefixes = array( 'elementor', 'wpda', 'wp-data-access', 'astra-addon' );

		foreach ( array( $wp_styles, $wp_scripts ) as $assets ) {
			if ( ! is_object( $assets ) || empty( $assets->queue ) ) {
				continue;
			}
			foreach ( (array) $assets->queue as $handle ) {
				foreach ( $prefixes as $prefix ) {
					if ( 0 === strpos( $handle, $prefix ) ) {
						$assets->dequeue( $handle );
						break;
					}
				}
			}
		}
	},
	999
);

/* ---------------------------------------------------------
 * 11. 电缆桥架等产品图换成主题内的 WebP（2026-12 追加）
 *
 *     uploads/2026/06 里那批产品图是 2048×2048 的 PNG，
 *     单张 2.5–3.3MB，电缆桥架页一次要下 7 张，合计约 21MB，
 *     手机/宽带都要等六七秒，这就是"内页很慢"的真正原因。
 *     其中还有 4 张在服务器上已经 404（钢制喷塑 / 钢制VCI / 不锈钢 /
 *     网站加入我们界面图片制作-1），页面上是空白缺图。
 *
 *     这里把同一批图压成 900px 宽的 WebP 放进本主题
 *     assets/img/prod/ 下（11 张合计 288KB），
 *     输出时把 HTML 里的旧 URL 直接换成本地文件。
 *     不动 uploads 里的原文件，后台换图后想恢复就把本段注释掉。
 * --------------------------------------------------------- */
add_action(
	'template_redirect',
	function () {
		if ( is_admin() || is_feed() || wp_doing_ajax() || is_customize_preview() ) {
			return;
		}
		ob_start(
			function ( $html ) {
				$ctype = '';
				foreach ( headers_list() as $header ) {
					if ( 0 === stripos( $header, 'content-type:' ) ) {
						$ctype = $header;
					}
				}
				if ( '' !== $ctype && false === stripos( $ctype, 'text/html' ) ) {
					return $html;
				}
				if ( ! is_string( $html ) || '' === $html ) {
					return $html;
				}

				$map = array(
					'不锈钢梯架-e1782287137242.png'             => 'tray-ss-ladder.webp',
					'钢制热镀锌梯架-e1782287118669.png'         => 'tray-gi-ladder.webp',
					'铝合金阳极氧化.png'                        => 'tray-al-anodized.webp',
					'铝合金喷涂.png'                            => 'tray-al-coated.webp',
					'铝合金-e1782287087750.png'                 => 'tray-al.webp',
					'钢制热镀锌.png'                            => 'tray-gi.webp',
					'高分子合金.png'                            => 'tray-polymer.webp',
					'不锈钢.png'                                => 'tray-ss.webp',
					'钢制喷塑.png'                              => 'tray-ss-powder.webp',
					'钢制VCI.png'                               => 'tray-vci.webp',
					'网站加入我们界面图片制作-1.png'            => 'tray-frp.webp',
				);

				$theme_uri = get_stylesheet_directory_uri() . '/assets/img/prod/';
				$host      = wp_parse_url( home_url(), PHP_URL_HOST );
				$bases     = array(
					'https://' . $host,
					'http://' . $host,
					'//' . $host,
					'',
				);

				$search  = array();
				$replace = array();
				foreach ( $map as $file => $webp ) {
					foreach ( $bases as $base ) {
						foreach ( array( $file, rawurlencode( $file ) ) as $name ) {
							$search[]  = $base . '/wp-content/uploads/2026/06/' . $name;
							$replace[] = $theme_uri . $webp;
						}
					}
				}

				$out = str_replace( $search, $replace, $html );

				return is_string( $out ) ? $out : $html;
			}
		);
	},
	2
);

/* ---------------------------------------------------------
 * 12. 全站去掉三个前台用不到的脚本（2026-12 追加）
 *
 *     - flexibility.min.js：Astra 的 IE10 polyfill，现在没人用 IE
 *     - wpda_rest_api.js / wpda：wp-data-access 插件的后台接口脚本
 *     - astra-pro-sites 的 template-preview/main.js：引导页脚本，前台误挂
 *     这三个删掉不影响任何页面功能，只是少几个请求。
 *     要恢复：把本段 add_action 注释掉。
 * --------------------------------------------------------- */
add_action(
	'wp_enqueue_scripts',
	function () {
		if ( is_admin() || is_customize_preview() ) {
			return;
		}
		global $wp_scripts;
		if ( ! is_object( $wp_scripts ) || empty( $wp_scripts->queue ) ) {
			return;
		}
		$prefixes = array( 'flexibility', 'wpda', 'wp-data-access', 'astra-pro-sites' );
		foreach ( (array) $wp_scripts->queue as $handle ) {
			foreach ( $prefixes as $prefix ) {
				if ( 0 === strpos( $handle, $prefix ) ) {
					$wp_scripts->dequeue( $handle );
					break;
				}
			}
		}
	},
	999
);
