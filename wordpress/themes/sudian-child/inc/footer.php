<?php
/**
 * 站点页脚（替代 Astra 页脚）
 *
 * @package Sudian
 */

defined( 'ABSPATH' ) || exit;

/**
 * 渲染页脚
 */
function sudian_render_footer() {
	static $done = false;

	if ( $done ) {
		return;
	}
	$done = true;

	$logo    = sudian_cfg( 'brand.logo_light' );
	$name    = sudian_cfg( 'brand.name' );
	$intro   = sudian_cfg( 'footer.intro' );
	$phone   = sudian_cfg( 'contact.phone' );
	$tel     = sudian_cfg( 'contact.phone_raw' );
	$email   = sudian_cfg( 'contact.email' );
	$address = sudian_cfg( 'contact.address' );
	$icp     = sudian_cfg( 'contact.icp' );
	$icp_url = sudian_cfg( 'contact.icp_url' );
	$year    = gmdate( 'Y' );
	?>
	<footer class="site-footer">
		<div class="container foot-top">
			<div class="foot-brand">
				<img src="<?php echo esc_url( $logo ); ?>" alt="<?php echo esc_attr( $name ); ?>" class="foot-mark">
				<p class="foot-name"><?php echo esc_html( $name ); ?>有限公司</p>
				<p class="foot-intro"><?php echo esc_html( $intro ); ?></p>
			</div>

			<div class="foot-col">
				<h5>检测服务</h5>
				<?php foreach ( (array) sudian_cfg( 'footer.service_links', array() ) as $link ) : ?>
					<a href="<?php echo esc_url( $link['url'] ); ?>"><?php echo esc_html( $link['label'] ); ?></a>
				<?php endforeach; ?>
			</div>

			<div class="foot-col">
				<h5>关于</h5>
				<?php foreach ( (array) sudian_cfg( 'footer.about_links', array() ) as $link ) : ?>
					<a href="<?php echo esc_url( $link['url'] ); ?>"><?php echo esc_html( $link['label'] ); ?></a>
				<?php endforeach; ?>
			</div>

			<div class="foot-col foot-contact">
				<h5>联系方式</h5>
				<a href="tel:<?php echo esc_attr( $tel ); ?>"><?php echo esc_html( $phone ); ?></a>
				<a href="mailto:<?php echo esc_attr( $email ); ?>"><?php echo esc_html( $email ); ?></a>
				<p><?php echo wp_kses_post( $address ); ?></p>
			</div>
		</div>

		<div class="container foot-bottom">
			<p>© <?php echo esc_html( $year ); ?> <?php echo esc_html( $name ); ?>有限公司 · 版权所有</p>
			<p><a href="<?php echo esc_url( $icp_url ); ?>" target="_blank" rel="noopener"><?php echo esc_html( $icp ); ?></a></p>
		</div>
	</footer>

	<button class="to-top" id="toTop" aria-label="回到顶部">↑</button>
	<?php
}