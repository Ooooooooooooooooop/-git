<?php
/**
 * Plugin Name:       苏电询价提交
 * Plugin URI:        https://www.jssdtc.com/
 * Description:       接收官网「检测能力查询与询价」页面的提交：存入数据库、发送邮件、推送钉钉群。配合前端页面使用。
 * Version:           1.0.1
 * Author:            江苏苏电质量检测有限公司
 * License:           GPL-2.0+
 * Text Domain:       sudian-inquiry
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit; // 禁止直接访问
}

define( 'SD_INQ_VERSION', '1.0.1' );
define( 'SD_INQ_OPTION', 'sd_inq_settings' );
define( 'SD_INQ_NONCE', 'sd_inq_submit' );
define( 'SD_INQ_LAST_NOTIFY', 'sd_inq_last_notify' );
define( 'SD_INQ_MAIL_ERROR', 'sd_inq_last_mail_error' );

/* ------------------------------------------------------------------
 * 激活：建询价记录表
 * ------------------------------------------------------------------ */
register_activation_hook( __FILE__, 'sd_inq_install' );
function sd_inq_install() {
	global $wpdb;
	$table = $wpdb->prefix . 'sudian_inquiries';
	$charset_collate = $wpdb->get_charset_collate();

	$sql = "CREATE TABLE {$table} (
		id BIGINT(20) UNSIGNED NOT NULL AUTO_INCREMENT,
		created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
		ip VARCHAR(45) NOT NULL DEFAULT '',
		company VARCHAR(150) NOT NULL DEFAULT '',
		contact VARCHAR(50) NOT NULL DEFAULT '',
		phone VARCHAR(50) NOT NULL DEFAULT '',
		email VARCHAR(100) NOT NULL DEFAULT '',
		sample_name VARCHAR(150) NOT NULL DEFAULT '',
		spec VARCHAR(150) NOT NULL DEFAULT '',
		qty VARCHAR(50) NOT NULL DEFAULT '',
		cycle VARCHAR(20) NOT NULL DEFAULT '',
		lang VARCHAR(20) NOT NULL DEFAULT '',
		remark TEXT NULL,
		items LONGTEXT NULL,
		item_count INT(11) NOT NULL DEFAULT 0,
		status VARCHAR(20) NOT NULL DEFAULT 'new',
		PRIMARY KEY (id),
		KEY created_at (created_at),
		KEY status (status)
	) {$charset_collate};";

	require_once ABSPATH . 'wp-admin/includes/upgrade.php';
	dbDelta( $sql );

	$opts = get_option( SD_INQ_OPTION );
	if ( false === $opts ) {
		add_option( SD_INQ_OPTION, array(
			'email_to'      => 'service@jssdtc.com',
			'ding_webhook'  => '',
			'ding_secret'   => '',
		) );
	}
}

function sd_inq_table() {
	global $wpdb;
	return $wpdb->prefix . 'sudian_inquiries';
}

function sd_inq_get_opts() {
	$defaults = array(
		'email_to'     => 'service@jssdtc.com',
		'ding_webhook' => '',
		'ding_secret'  => '',
	);
	return wp_parse_args( get_option( SD_INQ_OPTION, array() ), $defaults );
}

/* ------------------------------------------------------------------
 * 邮件失败原因记录（wp_mail 失败时 WP 触发）
 * ------------------------------------------------------------------ */
add_action( 'wp_mail_failed', 'sd_inq_on_mail_failed' );
function sd_inq_on_mail_failed( $error ) {
	$msg = is_wp_error( $error ) ? $error->get_error_message() : '未知邮件错误';
	update_option( SD_INQ_MAIL_ERROR, array(
		'time' => current_time( 'mysql' ),
		'msg'  => $msg,
	) );
}

/* ------------------------------------------------------------------
 * 后台菜单
 * ------------------------------------------------------------------ */
add_action( 'admin_menu', 'sd_inq_admin_menu' );
function sd_inq_admin_menu() {
	add_menu_page(
		'询价记录',
		'询价记录',
		'manage_options',
		'sd-inquiries',
		'sd_inq_render_list',
		'dashicons-email-alt',
		58
	);
	add_submenu_page(
		'sd-inquiries',
		'通知设置',
		'通知设置',
		'manage_options',
		'sd-inq-settings',
		'sd_inq_render_settings'
	);
}

add_action( 'admin_init', 'sd_inq_handle_admin_actions' );
function sd_inq_handle_admin_actions() {
	if ( ! is_admin() || ! current_user_can( 'manage_options' ) ) {
		return;
	}

	// 删除单条
	if ( isset( $_GET['page'], $_GET['action'], $_GET['id'] )
		&& 'sd-inquiries' === $_GET['page']
		&& 'delete' === $_GET['action'] ) {
		check_admin_referer( 'sd_inq_delete_' . intval( $_GET['id'] ) );
		global $wpdb;
		$wpdb->delete( sd_inq_table(), array( 'id' => intval( $_GET['id'] ) ), array( '%d' ) );
		wp_redirect( admin_url( 'admin.php?page=sd-inquiries&deleted=1' ) );
		exit;
	}

	// 导出 CSV
	if ( isset( $_GET['page'], $_GET['action'] )
		&& 'sd-inquiries' === $_GET['page']
		&& 'export_csv' === $_GET['action'] ) {
		check_admin_referer( 'sd_inq_export' );
		sd_inq_export_csv();
		exit;
	}
}

/* ------------------------------------------------------------------
 * 测试通知（设置页按钮）
 * ------------------------------------------------------------------ */
add_action( 'admin_init', 'sd_inq_handle_test' );
function sd_inq_handle_test() {
	if ( ! is_admin() || ! current_user_can( 'manage_options' ) || ! isset( $_GET['sd_test'] ) ) {
		return;
	}
	$type = sanitize_key( wp_unslash( $_GET['sd_test'] ) );
	if ( ! in_array( $type, array( 'mail', 'ding' ), true ) ) {
		return;
	}
	check_admin_referer( 'sd_inq_test_' . $type );

	if ( 'mail' === $type ) {
		$opts = sd_inq_get_opts();
		$to   = trim( $opts['email_to'] );
		if ( '' === $to ) {
			$to = 'service@jssdtc.com';
		}
		delete_option( SD_INQ_MAIL_ERROR );
		$ok = wp_mail(
			$to,
			'【苏电询价】测试邮件',
			"这是一封测试邮件。\n\n收到说明：官网询价的邮件通知配置正常。\n\n如未收到，请检查垃圾箱，或在服务器配置 SMTP（如 WP SMTP 插件）。"
		);
		$err = get_option( SD_INQ_MAIL_ERROR );
		if ( $ok ) {
			$msg = '测试邮件已发送至 ' . $to . '，请查收（含垃圾邮件箱）。';
		} else {
			$detail = $err && ! empty( $err['msg'] ) ? $err['msg'] : '服务器 mail() 失败（常见为 25 端口被封或未配 SMTP）。';
			$msg = '邮件发送失败：' . $detail . '。建议安装 WP SMTP 插件并使用企业邮箱（465/587）。';
		}
		set_transient( 'sd_inq_test_notice', array( 'ok' => (bool) $ok, 'msg' => $msg ), 60 );
	} else {
		$res = sd_inq_ding_post( '【官网询价】连通性测试：钉钉机器人配置正常，后续客户询价将推送到本群。' );
		set_transient( 'sd_inq_test_notice', array( 'ok' => $res['ok'], 'msg' => $res['msg'] ), 60 );
	}

	wp_redirect( admin_url( 'admin.php?page=sd-inq-settings' ) );
	exit;
}

function sd_inq_export_csv() {
	global $wpdb;
	$rows = $wpdb->get_results( "SELECT * FROM " . sd_inq_table() . " ORDER BY id DESC" );

	$filename = 'sudian-inquiries-' . gmdate( 'Ymd-His' ) . '.csv';
	header( 'Content-Type: text/csv; charset=utf-8' );
	header( 'Content-Disposition: attachment; filename="' . $filename . '"' );
	echo "\xEF\xBB\xBF"; // UTF-8 BOM，Excel 不乱码

	$out = fopen( 'php://output', 'w' );
	fputcsv( $out, array( 'ID', '提交时间', 'IP', '委托单位', '联系人', '电话', '邮箱', '样品名称', '规格型号', '数量', '期望周期', '报告语言', '项目数', '备注', '检测项目' ) );

	foreach ( $rows as $r ) {
		$items = json_decode( $r->items, true );
		$text  = array();
		if ( is_array( $items ) ) {
			foreach ( $items as $i ) {
				$text[] = ( $i['name'] ?? '' )
					. ( ! empty( $i['std'] ) ? '（' . $i['std'] . '）' : '' )
					. ( ! empty( $i['limit'] ) ? '；' . $i['limit'] : '' );
			}
		}
		fputcsv( $out, array(
			$r->id, $r->created_at, $r->ip, $r->company, $r->contact, $r->phone, $r->email,
			$r->sample_name, $r->spec, $r->qty, $r->cycle, $r->lang, $r->item_count,
			$r->remark, implode( ' | ', $text ),
		) );
	}
	fclose( $out );
}

/* ------------------------------------------------------------------
 * 后台：列表 / 详情
 * ------------------------------------------------------------------ */
function sd_inq_render_list() {
	if ( ! current_user_can( 'manage_options' ) ) {
		wp_die( '无权限' );
	}
	global $wpdb;
	$table = sd_inq_table();

	// 单条详情
	if ( isset( $_GET['view'] ) ) {
		$id = intval( $_GET['view'] );
		$r  = $wpdb->get_row( $wpdb->prepare( "SELECT * FROM {$table} WHERE id=%d", $id ) );
		if ( ! $r ) {
			echo '<div class="wrap"><p>记录不存在。</p><a href="' . esc_url( admin_url( 'admin.php?page=sd-inquiries' ) ) . '">返回列表</a></div>';
			return;
		}
		$items = json_decode( $r->items, true );
		?>
		<div class="wrap">
			<h1>询价详情 #<?php echo intval( $r->id ); ?></h1>
			<p><a href="<?php echo esc_url( admin_url( 'admin.php?page=sd-inquiries' ) ); ?>">&larr; 返回列表</a></p>
			<table class="form-table" style="max-width:900px;">
				<?php
				$pairs = array(
					'提交时间'   => $r->created_at,
					'IP'        => $r->ip,
					'委托单位'   => $r->company,
					'联系人'    => $r->contact,
					'电话'      => $r->phone,
					'邮箱'      => $r->email,
					'样品名称'   => $r->sample_name,
					'规格型号'   => $r->spec,
					'数量'      => $r->qty,
					'期望周期'   => $r->cycle,
					'报告语言'   => $r->lang,
					'备注'      => $r->remark,
				);
				foreach ( $pairs as $k => $v ) {
					echo '<tr><th style="width:120px;">' . esc_html( $k ) . '</th><td>' . nl2br( esc_html( $v ) ) . '</td></tr>';
				}
				?>
				<tr>
					<th>检测项目（<?php echo intval( $r->item_count ); ?>）</th>
					<td>
						<table class="widefat striped" style="max-width:760px;">
							<thead><tr><th style="width:40px;">#</th><th>项目</th><th>依据标准</th><th>限制范围</th></tr></thead>
							<tbody>
							<?php if ( is_array( $items ) && $items ) : ?>
								<?php foreach ( $items as $i => $it ) : ?>
									<tr>
										<td><?php echo intval( $i + 1 ); ?></td>
										<td><?php echo esc_html( $it['name'] ?? '' ); ?></td>
										<td><?php echo nl2br( esc_html( $it['std'] ?? '' ) ); ?></td>
										<td><?php echo esc_html( $it['limit'] ?? '' ); ?></td>
									</tr>
								<?php endforeach; ?>
							<?php else : ?>
								<tr><td colspan="4">无项目明细</td></tr>
							<?php endif; ?>
							</tbody>
						</table>
					</td>
				</tr>
			</table>
			<p>
				<a class="button" href="<?php echo esc_url( wp_nonce_url( admin_url( 'admin.php?page=sd-inquiries&action=delete&id=' . $r->id ), 'sd_inq_delete_' . $r->id ) ); ?>"
				   onclick="return confirm('确定删除该条询价记录？');">删除此记录</a>
			</p>
		</div>
		<?php
		return;
	}

	$rows = $wpdb->get_results( "SELECT * FROM {$table} ORDER BY id DESC LIMIT 200" );
	$export_url = wp_nonce_url( admin_url( 'admin.php?page=sd-inquiries&action=export_csv' ), 'sd_inq_export' );
	?>
	<div class="wrap">
		<h1 class="wp-heading-inline">询价记录</h1>
		<a href="<?php echo esc_url( $export_url ); ?>" class="page-title-action">导出 CSV</a>
		<?php if ( isset( $_GET['deleted'] ) ) : ?>
			<div class="notice notice-success is-dismissible"><p>已删除。</p></div>
		<?php endif; ?>
		<hr class="wp-header-end">
		<table class="widefat striped">
			<thead>
				<tr>
					<th>ID</th><th>时间</th><th>委托单位</th><th>联系人/电话</th><th>样品</th><th>项目数</th><th>备注</th><th>操作</th>
				</tr>
			</thead>
			<tbody>
			<?php if ( $rows ) : ?>
				<?php foreach ( $rows as $r ) : ?>
					<tr>
						<td><?php echo intval( $r->id ); ?></td>
						<td><?php echo esc_html( $r->created_at ); ?></td>
						<td><a href="<?php echo esc_url( admin_url( 'admin.php?page=sd-inquiries&view=' . $r->id ) ); ?>"><?php echo esc_html( $r->company ); ?></a></td>
						<td><?php echo esc_html( $r->contact ); ?><br><?php echo esc_html( $r->phone ); ?></td>
						<td><?php echo esc_html( $r->sample_name ); ?> <?php echo esc_html( $r->spec ); ?></td>
						<td><?php echo intval( $r->item_count ); ?></td>
						<td><?php echo esc_html( mb_strimwidth( $r->remark, 0, 40, '…' ) ); ?></td>
						<td>
							<a href="<?php echo esc_url( admin_url( 'admin.php?page=sd-inquiries&view=' . $r->id ) ); ?>">查看</a>
							|
							<a href="<?php echo esc_url( wp_nonce_url( admin_url( 'admin.php?page=sd-inquiries&action=delete&id=' . $r->id ), 'sd_inq_delete_' . $r->id ) ); ?>"
							   onclick="return confirm('确定删除？');" style="color:#a00;">删除</a>
						</td>
					</tr>
				<?php endforeach; ?>
			<?php else : ?>
				<tr><td colspan="8">暂无询价记录。客户提交后会显示在这里；若前台提示成功但这里为空，说明数据库表未创建或写入失败，请停用再启用本插件。</td></tr>
			<?php endif; ?>
			</tbody>
		</table>
		<p class="description">仅显示最近 200 条；完整数据可点「导出 CSV」。</p>
	</div>
	<?php
}

/* ------------------------------------------------------------------
 * 后台：通知设置
 * ------------------------------------------------------------------ */
function sd_inq_render_settings() {
	if ( ! current_user_can( 'manage_options' ) ) {
		wp_die( '无权限' );
	}
	$opts = sd_inq_get_opts();

	$test = get_transient( 'sd_inq_test_notice' );
	if ( $test ) {
		delete_transient( 'sd_inq_test_notice' );
		$cls = ! empty( $test['ok'] ) ? 'notice-success' : 'notice-error';
		echo '<div class="notice ' . esc_attr( $cls ) . ' is-dismissible"><p>' . esc_html( $test['msg'] ) . '</p></div>';
	}

	$last = get_option( SD_INQ_LAST_NOTIFY );
	if ( is_array( $last ) && ! empty( $last['time'] ) ) {
		$mail_color = ( '成功' === $last['mail'] ) ? '#1a7f37' : '#c0392b';
		$ding_color = ( '成功' === $last['ding'] || '未配置' === $last['ding'] ) ? '#1a7f37' : '#c0392b';
		echo '<div class="notice notice-info"><p>最近一次真实提交（#' . intval( $last['id'] ) . '，' . esc_html( $last['time'] ) . '）：'
			. '邮件 <b style="color:' . $mail_color . '">' . esc_html( $last['mail'] ) . '</b>　'
			. '钉钉 <b style="color:' . $ding_color . '">' . esc_html( $last['ding'] ) . '</b>'
			. '</p></div>';
	}

	$mail_err = get_option( SD_INQ_MAIL_ERROR );
	if ( is_array( $mail_err ) && ! empty( $mail_err['msg'] ) ) {
		echo '<div class="notice notice-error"><p>最近一次邮件错误（' . esc_html( $mail_err['time'] ) . '）：'
			. esc_html( $mail_err['msg'] ) . '。常见原因：服务器未配 SMTP / 25 端口被封，请安装 WP SMTP 插件。</p></div>';
	}

	$mail_test_url = wp_nonce_url(
		add_query_arg( array( 'page' => 'sd-inq-settings', 'sd_test' => 'mail' ), admin_url( 'admin.php' ) ),
		'sd_inq_test_mail'
	);
	$ding_test_url = wp_nonce_url(
		add_query_arg( array( 'page' => 'sd-inq-settings', 'sd_test' => 'ding' ), admin_url( 'admin.php' ) ),
		'sd_inq_test_ding'
	);
	?>
	<div class="wrap">
		<h1>询价通知设置</h1>

		<table class="form-table">
			<tr>
				<th scope="row">邮件收件人</th>
				<td>
					<input type="email" name="<?php echo esc_attr( SD_INQ_OPTION ); ?>[email_to]"
					       value="<?php echo esc_attr( $opts['email_to'] ); ?>" class="regular-text">
					<p class="description">询价提交后发送到该邮箱，多个邮箱用英文逗号分隔。需服务器已配置 SMTP（如 WP SMTP 插件），否则可能进垃圾箱或发送失败。</p>
				</td>
			</tr>
			<tr>
				<th scope="row">钉钉机器人 Webhook</th>
				<td>
					<input type="url" name="<?php echo esc_attr( SD_INQ_OPTION ); ?>[ding_webhook]"
					       value="<?php echo esc_attr( $opts['ding_webhook'] ); ?>" class="regular-text" style="width:520px;"
					       placeholder="https://oapi.dingtalk.com/robot/send?access_token=xxxx">
					<p class="description">在钉钉群「群设置 → 智能群助手 → 添加机器人 → 自定义」获取。留空则不推送钉钉。</p>
				</td>
			</tr>
			<tr>
				<th scope="row">钉钉加签密钥（可选）</th>
				<td>
					<input type="text" name="<?php echo esc_attr( SD_INQ_OPTION ); ?>[ding_secret]"
					       value="<?php echo esc_attr( $opts['ding_secret'] ); ?>" class="regular-text" style="width:520px;"
					       placeholder="SECxxxxxxxx（机器人安全设置选「加签」时填写）">
					<p class="description">若机器人安全设置使用「加签」，把 SEC 开头的密钥填这里；若使用「自定义关键词」，请确保关键词包含「询价」（本插件消息标题已含）。</p>
				</td>
			</tr>
		</table>
		<?php submit_button( '保存设置' ); ?>

		<hr>
		<h2>发送测试</h2>
		<p>保存设置后，点下面按钮可分别验证邮件和钉钉，结果会显示在本页顶部：</p>
		<p>
			<a class="button" href="<?php echo esc_url( $mail_test_url ); ?>">发送测试邮件</a>
			<a class="button" href="<?php echo esc_url( $ding_test_url ); ?>">发送测试钉钉消息</a>
		</p>

		<hr>
		<h2>使用说明</h2>
		<ol>
			<li>把官网「检测能力查询与询价」页面的提交按钮接到本插件（页面 HTML 已内置，安装并启用本插件后自动生效）。</li>
			<li>客户提交后：数据存入数据库（菜单「询价记录」）、发送邮件、推送钉钉。</li>
			<li>未配置钉钉 Webhook 时只发邮件；邮件收件人留空则使用默认 service@jssdtc.com。</li>
			<li>若前台提示成功但没收到通知：先看「询价记录」有无数据，再用上面的测试按钮定位是邮件还是钉钉问题。</li>
		</ol>
	</div>
	<?php
}

add_action( 'admin_init', 'sd_inq_register_settings' );
function sd_inq_register_settings() {
	register_setting( SD_INQ_OPTION, SD_INQ_OPTION, array(
		'sanitize_callback' => function ( $input ) {
			$out = array();
			$out['email_to']    = sanitize_text_field( $input['email_to'] ?? '' );
			$out['ding_webhook'] = esc_url_raw( $input['ding_webhook'] ?? '' );
			$out['ding_secret'] = sanitize_text_field( $input['ding_secret'] ?? '' );
			return $out;
		},
	) );
}

/* ------------------------------------------------------------------
 * 前台：输出 AJAX 地址与 nonce
 * ------------------------------------------------------------------ */
add_action( 'wp_footer', 'sd_inq_localize' );
function sd_inq_localize() {
	if ( is_admin() ) {
		return;
	}
	echo '<script>window.SUDIAN_INQ=' . wp_json_encode( array(
		'ajaxurl' => admin_url( 'admin-ajax.php' ),
		'nonce'   => wp_create_nonce( SD_INQ_NONCE ),
	) ) . ';</script>' . "\n";
}

/* ------------------------------------------------------------------
 * AJAX 提交
 * ------------------------------------------------------------------ */
add_action( 'wp_ajax_sd_inq_submit', 'sd_inq_handle_submit' );
add_action( 'wp_ajax_nopriv_sd_inq_submit', 'sd_inq_handle_submit' );
function sd_inq_handle_submit() {
	check_ajax_referer( SD_INQ_NONCE, 'nonce' );

	// 简单限流：同一 IP 每分钟最多 5 次
	$ip = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
	$rate_key = 'sd_inq_rate_' . md5( $ip );
	$count = (int) get_transient( $rate_key );
	if ( $count >= 5 ) {
		wp_send_json_error( array( 'msg' => '提交过于频繁，请稍后再试或直接电话联系我们。' ), 429 );
	}
	set_transient( $rate_key, $count + 1, 60 );

	$fields = array(
		'company'      => 150,
		'contact'      => 50,
		'phone'        => 50,
		'email'        => 100,
		'sample_name'  => 150,
		'spec'         => 150,
		'qty'          => 50,
		'cycle'        => 20,
		'lang'         => 20,
		'remark'       => 2000,
	);
	$data = array();
	foreach ( $fields as $k => $len ) {
		$val = isset( $_POST[ $k ] ) ? wp_unslash( $_POST[ $k ] ) : '';
		$val = is_string( $val ) ? trim( $val ) : '';
		$data[ $k ] = mb_substr( sanitize_text_field( $val ), 0, $len );
	}
	$data['email'] = sanitize_email( $data['email'] );

	if ( '' === $data['company'] || '' === $data['phone'] ) {
		wp_send_json_error( array( 'msg' => '请填写委托单位和联系电话。' ), 400 );
	}

	// 项目明细
	$items = array();
	if ( isset( $_POST['items'] ) ) {
		$raw = json_decode( wp_unslash( $_POST['items'] ), true );
		if ( is_array( $raw ) ) {
			foreach ( $raw as $it ) {
				if ( ! is_array( $it ) ) {
					continue;
				}
				$name  = mb_substr( sanitize_text_field( $it['name'] ?? '' ), 0, 200 );
				$std   = mb_substr( sanitize_text_field( $it['std'] ?? '' ), 0, 300 );
				$limit = mb_substr( sanitize_text_field( $it['limit'] ?? '' ), 0, 500 );
				if ( '' === $name ) {
					continue;
				}
				$items[] = array( 'name' => $name, 'std' => $std, 'limit' => $limit );
				if ( count( $items ) >= 200 ) {
					break;
				}
			}
		}
	}
	if ( empty( $items ) ) {
		wp_send_json_error( array( 'msg' => '请至少选择一个检测项目。' ), 400 );
	}

	global $wpdb;
	$inserted = $wpdb->insert(
		sd_inq_table(),
		array(
			'ip'           => $ip,
			'company'      => $data['company'],
			'contact'      => $data['contact'],
			'phone'        => $data['phone'],
			'email'        => $data['email'],
			'sample_name'  => $data['sample_name'],
			'spec'         => $data['spec'],
			'qty'          => $data['qty'],
			'cycle'        => $data['cycle'],
			'lang'         => $data['lang'],
			'remark'       => $data['remark'],
			'items'        => wp_json_encode( $items, JSON_UNESCAPED_UNICODE ),
			'item_count'   => count( $items ),
			'status'       => 'new',
		),
		array( '%s','%s','%s','%s','%s','%s','%s','%s','%s','%s','%s','%s','%s','%d','%s' )
	);

	if ( false === $inserted ) {
		wp_send_json_error( array( 'msg' => '保存失败，请稍后重试或电话联系。' ), 500 );
	}
	$id = (int) $wpdb->insert_id;

	$mail_ok = sd_inq_send_email( $data, $items, $id );
	$ding    = sd_inq_send_dingtalk( $data, $items, $id );

	update_option( SD_INQ_LAST_NOTIFY, array(
		'time' => current_time( 'mysql' ),
		'id'   => $id,
		'mail' => $mail_ok ? '成功' : '失败',
		'ding' => ! empty( $ding['skipped'] ) ? '未配置' : ( ! empty( $ding['ok'] ) ? '成功' : '失败：' . ( $ding['msg'] ?? '未知' ) ),
	) );

	wp_send_json_success( array(
		'msg' => '提交成功，我们会尽快与您联系。',
		'id'  => $id,
	) );
}

/* ------------------------------------------------------------------
 * 邮件通知（返回 bool）
 * ------------------------------------------------------------------ */
function sd_inq_send_email( $d, $items, $id ) {
	$opts = sd_inq_get_opts();
	$to   = trim( $opts['email_to'] );
	if ( '' === $to ) {
		$to = 'service@jssdtc.com';
	}

	$subject = sprintf( '【官网询价】%s（%d项，#%d）', $d['company'], count( $items ), $id );

	$rows = '';
	foreach ( $items as $i => $it ) {
		$rows .= '<tr>'
			. '<td style="text-align:center">' . ( $i + 1 ) . '</td>'
			. '<td>' . esc_html( $it['name'] ) . '</td>'
			. '<td>' . nl2br( esc_html( $it['std'] ) ) . '</td>'
			. '<td>' . esc_html( $it['limit'] ) . '</td>'
			. '</tr>';
	}

	$info = function ( $label, $val ) {
		return $val !== '' ? '<b>' . esc_html( $label ) . '：</b>' . esc_html( $val ) . '　' : '';
	};

	$html = '<div style="font-family:Microsoft YaHei,Arial,sans-serif;font-size:14px;color:#1f2733;">'
		. '<h2 style="margin:0 0 12px;">检测需求询价 #' . intval( $id ) . '</h2>'
		. '<p style="line-height:2;">'
		. $info( '委托单位', $d['company'] )
		. $info( '联系人', $d['contact'] )
		. $info( '电话', $d['phone'] )
		. $info( '邮箱', $d['email'] ) . '<br>'
		. $info( '样品名称', $d['sample_name'] )
		. $info( '规格型号', $d['spec'] )
		. $info( '数量', $d['qty'] ) . '<br>'
		. $info( '期望周期', $d['cycle'] )
		. $info( '报告语言', $d['lang'] )
		. ( $d['remark'] !== '' ? '<br><b>备注：</b>' . nl2br( esc_html( $d['remark'] ) ) : '' )
		. '</p>'
		. '<table border="1" cellspacing="0" cellpadding="6" style="border-collapse:collapse;width:100%;font-size:13px;">'
		. '<thead><tr style="background:#f2f2f2;"><th>#</th><th>检测项目</th><th>依据标准</th><th>限制范围</th></tr></thead>'
		. '<tbody>' . $rows . '</tbody></table>'
		. '<p style="color:#888;font-size:12px;margin-top:14px;">本邮件由官网询价页面自动提交，仅用于需求沟通，最终以双方确认的委托合同或委托书为准。</p>'
		. '</div>';

	$headers = array( 'Content-Type: text/html; charset=UTF-8' );
	$ok = wp_mail( $to, $subject, $html, $headers );
	if ( $ok ) {
		delete_option( SD_INQ_MAIL_ERROR );
	}
	return (bool) $ok;
}

/* ------------------------------------------------------------------
 * 钉钉底层发送（返回 [ok,msg,skipped]）
 * ------------------------------------------------------------------ */
function sd_inq_ding_post( $content ) {
	$opts = sd_inq_get_opts();
	$url  = trim( $opts['ding_webhook'] );
	if ( '' === $url ) {
		return array( 'ok' => true, 'skipped' => true, 'msg' => '未配置钉钉 Webhook，已跳过。' );
	}

	$secret = trim( $opts['ding_secret'] );
	if ( $secret ) {
		$timestamp = round( microtime( true ) * 1000 );
		$string_to_sign = $timestamp . "\n" . $secret;
		$sign = urlencode( base64_encode( hash_hmac( 'sha256', $string_to_sign, $secret, true ) ) );
		$url .= ( strpos( $url, '?' ) === false ? '?' : '&' )
			. 'timestamp=' . $timestamp . '&sign=' . $sign;
	}

	$body = wp_json_encode( array(
		'msgtype' => 'text',
		'text'    => array( 'content' => $content ),
	), JSON_UNESCAPED_UNICODE );

	$resp = wp_remote_post( $url, array(
		'headers' => array( 'Content-Type' => 'application/json; charset=utf-8' ),
		'body'    => $body,
		'timeout' => 15,
	) );

	if ( is_wp_error( $resp ) ) {
		return array( 'ok' => false, 'msg' => '服务器请求钉钉失败：' . $resp->get_error_message() );
	}

	$raw  = wp_remote_retrieve_body( $resp );
	$json = json_decode( $raw, true );
	if ( is_array( $json ) && isset( $json['errcode'] ) && (int) $json['errcode'] === 0 ) {
		return array( 'ok' => true, 'msg' => '钉钉返回成功。' );
	}

	$errmsg = is_array( $json ) && ! empty( $json['errmsg'] ) ? $json['errmsg'] : $raw;
	$code   = is_array( $json ) && isset( $json['errcode'] ) ? $json['errcode'] : '?';
	return array(
		'ok'  => false,
		'msg' => '钉钉拒绝（errcode=' . $code . '）：' . $errmsg
			. '。常见：关键词不匹配（消息需含设置的关键词，如“询价”）、加签密钥错误、Webhook 已失效或被限流。',
	);
}

/* ------------------------------------------------------------------
 * 钉钉询价通知
 * ------------------------------------------------------------------ */
function sd_inq_send_dingtalk( $d, $items, $id ) {
	$lines = array();
	$lines[] = '【官网询价】新询价 #' . intval( $id );
	$lines[] = '单位：' . $d['company'];
	if ( $d['contact'] || $d['phone'] ) {
		$lines[] = '联系人/电话：' . trim( $d['contact'] . ' / ' . $d['phone'], ' /' );
	}
	if ( $d['email'] ) {
		$lines[] = '邮箱：' . $d['email'];
	}
	if ( $d['sample_name'] || $d['spec'] || $d['qty'] ) {
		$lines[] = '样品：' . trim( $d['sample_name'] . ' ' . $d['spec'] . ' ' . $d['qty'] );
	}
	if ( $d['cycle'] || $d['lang'] ) {
		$lines[] = '周期/语言：' . trim( $d['cycle'] . ' / ' . $d['lang'], ' /' );
	}
	$lines[] = '项目数：' . count( $items );
	foreach ( array_slice( $items, 0, 20 ) as $i => $it ) {
		$line = ( $i + 1 ) . '. ' . $it['name'];
		if ( $it['std'] ) {
			$line .= '（' . str_replace( "\n", ' ', $it['std'] ) . '）';
		}
		$lines[] = $line;
	}
	if ( count( $items ) > 20 ) {
		$lines[] = '…其余 ' . ( count( $items ) - 20 ) . ' 项见后台/邮件';
	}
	if ( $d['remark'] ) {
		$lines[] = '备注：' . $d['remark'];
	}

	return sd_inq_ding_post( implode( "\n", $lines ) );
}
