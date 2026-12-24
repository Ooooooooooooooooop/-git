<?php
/**
 * 检测中心模板
 *
 * 对应页面：/index.php/report-center/（page id 43，slug = report-center）
 * 原页面只有「检测项目分类」四个入口 + CTA，这里用统一的深色页头与编号卡片重排，
 * 四个入口的标题与链接与原页面完全一致，改文案改 inc/config.php 的 services 节点。
 *
 * @package Sudian
 */

defined( 'ABSPATH' ) || exit;

get_header();

$sudian_services = sudian_cfg( 'services', array() );
$sudian_items    = isset( $sudian_services['items'] ) ? (array) $sudian_services['items'] : array();
$sudian_contact  = sudian_cfg( 'contact', array() );
?>

<main class="page-generic">

	<section class="page-hero page-hero--flat">
		<div class="container page-hero-inner">
			<p class="kicker kicker-light reveal">TEST CENTER</p>
			<h1 class="reveal" data-delay="1">检测中心</h1>
			<nav class="page-crumb reveal" data-delay="2">
				<a href="<?php echo esc_url( home_url( '/' ) ); ?>">首页</a>
				<i>/</i>
				<span>检测中心</span>
			</nav>
		</div>
	</section>

	<section class="sec center-cats">
		<div class="container">
			<div class="sec-head">
				<div class="sec-head-row">
					<h2 class="reveal">检测项目分类</h2>
					<p class="sec-desc reveal" data-delay="1">按产品类别选择对应检测板块，查看检测对象、执行标准与样品要求。</p>
				</div>
			</div>

			<div class="cat-grid">
				<?php
				$sudian_i = 0;
				foreach ( $sudian_items as $sudian_item ) :
					$sudian_i++;
					$sudian_delay = $sudian_i > 1 ? ' data-delay="' . min( $sudian_i - 1, 3 ) . '"' : '';
					?>
					<a class="cat-card reveal"<?php echo $sudian_delay; // phpcs:ignore ?> href="<?php echo esc_url( $sudian_item['url'] ); ?>">
						<img src="<?php echo esc_url( $sudian_item['img'] ); ?>" alt="<?php echo esc_attr( $sudian_item['title'] ); ?>" loading="lazy">
						<span class="cat-body">
							<span class="cat-idx"><?php echo esc_html( str_pad( (string) $sudian_i, 2, '0', STR_PAD_LEFT ) ); ?></span>
							<h3><?php echo esc_html( $sudian_item['title'] ); ?></h3>
							<span class="cat-desc"><?php echo esc_html( isset( $sudian_item['desc'] ) ? $sudian_item['desc'] : '' ); ?></span>
							<span class="cat-more">查看检测项目 →</span>
						</span>
					</a>
				<?php endforeach; ?>
			</div>
		</div>
	</section>

	<section class="cta">
		<div class="container cta-grid">
			<div class="cta-main">
				<p class="kicker">CONTACT</p>
				<h2><?php echo wp_kses_post( sudian_cfg( 'cta.title' ) ); ?></h2>
				<p><?php echo esc_html( sudian_cfg( 'cta.text' ) ); ?></p>
			</div>
			<div class="cta-side">
				<a class="cta-tel" href="tel:<?php echo esc_attr( $sudian_contact['phone_raw'] ); ?>"><?php echo esc_html( $sudian_contact['phone'] ); ?></a>
				<a class="btn btn-primary" href="<?php echo esc_url( home_url( '/index.php/%e8%81%94%e7%b3%bb%e6%88%91%e4%bb%ac/' ) ); ?>">委托检测</a>
			</div>
		</div>
	</section>

</main>

<?php
get_footer();