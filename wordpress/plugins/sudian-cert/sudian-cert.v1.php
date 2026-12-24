<?php
/**
 * Plugin Name: 苏电证书查询
 * Plugin URI:  https://jssdtc.com/
 * Description: 职业培训合格证书数据管理（后台可视化录入）+ 前端核验接口（按证书编号单条查询，不返回全量名单）。
 * Version:     1.0.0
 * Author:      江苏苏电质量检测有限公司
 * Text Domain: sudian-cert
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'SUDIAN_CERT_VERSION', '1.0.0' );
define( 'SUDIAN_CERT_CPT', 'sudian_cert' );
define( 'SUDIAN_CERT_RATE_LIMIT', 12 ); // 同一 IP 每分钟最多查询次数

/* =========================================================
 * 一、证书字段定义（后台表单与接口白名单共用这一份）
 * ========================================================= */
function sudian_cert_fields() {
	return array(
		'name'     => array( 'label' => '姓名', 'type' => 'text', 'required' => true ),
		'idcard'   => array( 'label' => '身份证号', 'type' => 'text', 'hint' => '建议只填脱敏写法，如 320102********1234' ),
		'category' => array( 'label' => '培训人员类别', 'type' => 'text' ),
		'start'    => array( 'label' => '培训开始日期', 'type' => 'date' ),
		'end'      => array( 'label' => '培训结束日期', 'type' => 'date' ),
		'org'      => array( 'label' => '培训机构', 'type' => 'text' ),
		'major'    => array( 'label' => '专业（工种）', 'type' => 'text' ),
		'result'   => array( 'label' => '成绩', 'type' => 'text', 'default' => '合格' ),
		'issue'    => array( 'label' => '发证日期', 'type' => 'date' ),
		'valid'    => array( 'label' => '有效期限', 'type' => 'text', 'default' => '三年' ),
	);
}

/* =========================================================
 * 二、注册自定义文章类型（后台「证书管理」菜单）
 * ========================================================= */
add_action( 'init', 'sudian_cert_register_cpt' );
function sudian_cert_register_cpt() {
	register_post_type(
		SUDIAN_CERT_CPT,
		array(
			'labels'          => array(
				'name'           => '证书管理',
				'singular_name'  => '证书',
				'menu_name'      => '证书管理',
				'add_new'        => '新增证书',
				'add_new_item'   => '新增证书',
				'edit_item'      => '编辑证书',
				'view_item'      => '查看证书',
				'search_items'   => '搜索证书',
				'not_found'      => '还没有证书记录',
				'not_found_in_trash' => '回收站里没有证书',
			),
			'public'          => false,
			'show_ui'         => true,
			'show_in_menu'    => true,
			'show_in_rest'    => false,
			'menu_icon'       => 'dashicons-awards',
			'menu_position'   => 26,
			'supports'        => array( 'title' ),
			'capability_type' => 'post',
			'map_meta_cap'    => true,
			'has_archive'     => false,
			'rewrite'         => false,
		)
	);
}

/* =========================================================
 * 三、后台录入表单
 * ========================================================= */
add_action( 'add_meta_boxes', 'sudian_cert_add_box' );
function sudian_cert_add_box() {
	add_meta_box(
		'sudian_cert_fields',
		'证书信息',
		'sudian_cert_render_box',
		SUDIAN_CERT_CPT,
		'normal',
		'high'
	);
}

function sudian_cert_render_box( $post ) {
	wp_nonce_field( 'sudian_cert_save', 'sudian_cert_nonce' );
	echo '<style>.sudian-grid{display:grid;grid-template-columns:160px 1fr;gap:12px 16px;max-width:820px}'
		. '.sudian-grid label{font-weight:600;padding-top:6px}'
		. '.sudian-grid input{width:100%;max-width:420px}'
		. '.sudian-grid .hint{display:block;color:#666;font-size:12px;margin-top:4px}'
		. '.sudian-no{background:#f6f7f7;border:1px solid #dcdcde;padding:12px 14px;max-width:820px;margin:0 0 16px}'
		. '</style>';

	echo '<div class="sudian-no"><strong>证书编号</strong> = 本文标题，填写规则：6–32 位，只能是大写字母、数字、连字符（-）或下划线（_）。<br>'
		. '用户在前台输入时不分大小写，例：<code>SDVT-2026-0001</code></div>';

	echo '<div class="sudian-grid">';
	foreach ( sudian_cert_fields() as $key => $field ) {
		$value = get_post_meta( $post->ID, '_sudian_' . $key, true );
		if ( '' === $value && isset( $field['default'] ) ) {
			$value = $field['default'];
		}
		printf(
			'<label for="sudian_%1$s">%2$s%3$s</label><div><input type="%4$s" id="sudian_%1$s" name="sudian_%1$s" value="%5$s">',
			esc_attr( $key ),
			esc_html( $field['label'] ),
			! empty( $field['required'] ) ? ' <span style="color:#d63638">*</span>' : '',
			'date' === $field['type'] ? 'date' : 'text',
			esc_attr( $value )
		);
		if ( ! empty( $field['hint'] ) ) {
			echo '<span class="hint">' . esc_html( $field['hint'] ) . '</span>';
		}
		echo '</div>';
	}
	echo '</div>';
}

add_action( 'save_post_' . SUDIAN_CERT_CPT, 'sudian_cert_save_meta', 10, 2 );
function sudian_cert_save_meta( $post_id, $post ) {
	if ( ! isset( $_POST['sudian_cert_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['sudian_cert_nonce'] ) ), 'sudian_cert_save' ) ) {
		return;
	}
	if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
		return;
	}
	if ( ! current_user_can( 'edit_post', $post_id ) ) {
		return;
	}

	foreach ( sudian_cert_fields() as $key => $field ) {
		$raw = isset( $_POST[ 'sudian_' . $key ] ) ? wp_unslash( $_POST[ 'sudian_' . $key ] ) : '';
		if ( 'date' === $field['type'] ) {
			$raw = preg_match( '/^\d{4}-\d{2}-\d{2}$/', $raw ) ? $raw : '';
		} else {
			$raw = sanitize_text_field( $raw );
		}
		update_post_meta( $post_id, '_sudian_' . $key, $raw );
	}
}

/* 标题（即证书编号）统一转大写并去掉空格，避免录入时大小写不一致 */
add_filter( 'wp_insert_post_data', 'sudian_cert_normalize_title', 10, 2 );
function sudian_cert_normalize_title( $data, $postarr ) {
	if ( isset( $data['post_type'] ) && SUDIAN_CERT_CPT === $data['post_type'] && ! empty( $data['post_title'] ) ) {
		$data['post_title'] = strtoupper( trim( preg_replace( '/\s+/', '', $data['post_title'] ) ) );
	}
	return $data;
}

/* 后台列表：显示编号与姓名列 */
add_filter( 'manage_' . SUDIAN_CERT_CPT . '_posts_columns', 'sudian_cert_columns' );
function sudian_cert_columns( $cols ) {
	$new = array();
	foreach ( $cols as $k => $v ) {
		$new[ $k ] = $v;
		if ( 'title' === $k ) {
			$new['cert_name'] = '姓名';
			$new['cert_major'] = '专业（工种）';
			$new['cert_issue'] = '发证日期';
		}
	}
	unset( $new['date'] );
	return $new;
}

add_action( 'manage_' . SUDIAN_CERT_CPT . '_posts_custom_column', 'sudian_cert_column_value', 10, 2 );
function sudian_cert_column_value( $col, $post_id ) {
	$map = array(
		'cert_name'  => '_sudian_name',
		'cert_major' => '_sudian_major',
		'cert_issue' => '_sudian_issue',
	);
	if ( isset( $map[ $col ] ) ) {
		echo esc_html( get_post_meta( $post_id, $map[ $col ], true ) );
	}
}

/* =========================================================
 * 四、前台核验接口
 *    GET /wp-json/sudian/v1/cert?no=SDVT-2026-0001
 * ========================================================= */
add_action( 'rest_api_init', 'sudian_cert_register_route' );
function sudian_cert_register_route() {
	register_rest_route(
		'sudian/v1',
		'/cert',
		array(
			'methods'             => 'GET',
			'callback'            => 'sudian_cert_query',
			'permission_callback' => '__return_true',
			'args'                => array(
				'no' => array(
					'required'          => true,
					'sanitize_callback' => 'sudian_cert_normalize_no',
				),
			),
		)
	);
}

function sudian_cert_normalize_no( $raw ) {
	$no = strtoupper( trim( (string) $raw ) );
	$no = str_replace( array( '－', '—', '–', '　' ), array( '-', '-', '-', '' ), $no );
	$no = preg_replace( '/\s+/', '', $no );
	return $no;
}

function sudian_cert_mask_idcard( $id ) {
	$id = trim( (string) $id );
	if ( $id === '' ) {
		return '';
	}
	if ( false !== strpos( $id, '*' ) ) {
		return $id; // 后台已按脱敏写法录入，原样返回
	}
	$len = strlen( $id );
	if ( $len <= 8 ) {
		return $id;
	}
	return substr( $id, 0, 6 ) . str_repeat( '*', $len - 10 ) . substr( $id, -4 );
}

function sudian_cert_query( WP_REST_Request $req ) {
	$no = $req->get_param( 'no' );

	if ( ! preg_match( '/^[A-Z0-9][A-Z0-9\-_]{5,31}$/', $no ) ) {
		return new WP_REST_Response(
			array(
				'found' => false,
				'error' => 'format',
				'msg'   => '证书编号格式不正确',
			),
			200
		);
	}

	// 限流：同一 IP 每分钟最多 N 次
	$ip  = isset( $_SERVER['REMOTE_ADDR'] ) ? $_SERVER['REMOTE_ADDR'] : '0.0.0.0';
	$key = 'sudian_cert_rl_' . md5( $ip );
	$hit = (int) get_transient( $key );
	if ( $hit >= SUDIAN_CERT_RATE_LIMIT ) {
		return new WP_REST_Response(
			array(
				'found' => false,
				'error' => 'rate',
				'msg'   => '查询过于频繁，请稍后再试',
			),
			429
		);
	}
	set_transient( $key, $hit + 1, MINUTE_IN_SECONDS );

	$q = new WP_Query(
		array(
			'post_type'              => SUDIAN_CERT_CPT,
			'post_status'            => 'publish',
			'title'                  => $no,
			'posts_per_page'         => 1,
			'no_found_rows'          => true,
			'update_post_meta_cache' => true,
			'update_post_term_cache' => false,
		)
	);

	$found = $q->have_posts() ? $q->posts[0] : null;

	sudian_cert_write_log( $no, $found ? 'HIT' : 'MISS' );

	if ( ! $found ) {
		return new WP_REST_Response(
			array(
				'found' => false,
				'error' => 'notfound',
				'msg'   => '未查询到该证书',
			),
			200
		);
	}

	$out = array( 'no' => $found->post_title );
	foreach ( sudian_cert_fields() as $key => $field ) {
		$val = get_post_meta( $found->ID, '_sudian_' . $key, true );
		if ( 'idcard' === $key ) {
			$val = sudian_cert_mask_idcard( $val );
		}
		$out[ $key ] = (string) $val;
	}

	return new WP_REST_Response(
		array(
			'found' => true,
			'cert'  => $out,
		),
		200
	);
}

/* =========================================================
 * 五、查询行为日志（存在 options 里，只留最近 300 条）
 * ========================================================= */
function sudian_cert_write_log( $no, $result ) {
	$log = get_option( 'sudian_cert_recent', array() );
	if ( ! is_array( $log ) ) {
		$log = array();
	}
	array_unshift(
		$log,
		array(
			'time'   => current_time( 'mysql' ),
			'ip'     => isset( $_SERVER['REMOTE_ADDR'] ) ? $_SERVER['REMOTE_ADDR'] : '',
			'no'     => $no,
			'result' => $result,
		)
	);
	update_option( 'sudian_cert_recent', array_slice( $log, 0, 300 ), false );
}

/* =========================================================
 * 六、后台「最近查询」页面
 * ========================================================= */
add_action( 'admin_menu', 'sudian_cert_add_log_page' );
function sudian_cert_add_log_page() {
	add_submenu_page(
		'edit.php?post_type=' . SUDIAN_CERT_CPT,
		'最近查询',
		'最近查询',
		'manage_options',
		'sudian-cert-log',
		'sudian_cert_render_log_page'
	);
}

function sudian_cert_render_log_page() {
	$log = get_option( 'sudian_cert_recent', array() );
	echo '<div class="wrap"><h1>最近查询记录</h1>';
	echo '<p>只保留最近 300 条，用于核对"何时有人查询过某编号"。</p>';
	if ( empty( $log ) ) {
		echo '<p>暂无查询记录。</p></div>';
		return;
	}
	echo '<table class="widefat striped" style="max-width:900px"><thead><tr>'
		. '<th>时间</th><th>IP</th><th>证书编号</th><th>结果</th></tr></thead><tbody>';
	foreach ( $log as $row ) {
		printf(
			'<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>',
			esc_html( $row['time'] ),
			esc_html( $row['ip'] ),
			esc_html( $row['no'] ),
			'HIT' === $row['result'] ? '<span style="color:#007017">命中</span>' : '<span style="color:#b32d2e">未命中</span>'
		);
	}
	echo '</tbody></table></div>';
}

/* =========================================================
 * 七、启用插件时刷新固定链接（让 REST 路由立刻可用）
 * ========================================================= */
register_activation_hook( __FILE__, 'sudian_cert_activate' );
function sudian_cert_activate() {
	sudian_cert_register_cpt();
	flush_rewrite_rules();
}

register_deactivation_hook( __FILE__, 'sudian_cert_deactivate' );
function sudian_cert_deactivate() {
	flush_rewrite_rules();
}