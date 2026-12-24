<?php
/**
 * 关于我们页面模板
 *
 * 对应页面：/index.php/aboutus/（slug = aboutus）
 * 文字与原 Elementor 页面完全一致，只重排版式；
 * 内容集中在 inc/config.php 的 about_page 节点，改文案不用动模板。
 *
 * @package Sudian
 */

get_header();

$about   = sudian_cfg( 'about_page', array() );
$hero    = isset( $about['hero'] ) ? $about['hero'] : array();
$intro   = isset( $about['intro'] ) ? $about['intro'] : array();
$culture = isset( $about['culture'] ) ? $about['culture'] : array();
$certs   = isset( $about['certs'] ) ? $about['certs'] : array();
?>

<main class="abt-page">

	<!-- 页面头 -->
	<section class="page-hero">
		<div class="page-hero-bg" style="background-image:url('<?php echo esc_url( $hero['image'] ); ?>')"></div>
		<div class="page-hero-veil"></div>
		<div class="container page-hero-inner">
			<p class="kicker kicker-light reveal"><?php echo esc_html( $hero['title_en'] ); ?></p>
			<h1 class="reveal" data-delay="1"><?php echo esc_html( $hero['title'] ); ?></h1>
		</div>
	</section>

	<!-- 公司简介 -->
	<section class="sec abt-intro">
		<div class="container abt-grid">
			<figure class="abt-photo reveal">
				<img src="<?php echo esc_url( $intro['image'] ); ?>" alt="<?php echo esc_attr( $intro['title'] ); ?>" width="283" height="243">
			</figure>
			<div class="abt-body reveal" data-delay="1">
				<h2><?php echo esc_html( $intro['title'] ); ?></h2>
				<p class="abt-sub"><?php echo esc_html( $intro['sub'] ); ?></p>
				<p><?php echo esc_html( $intro['text'] ); ?></p>
			</div>
		</div>
	</section>

	<!-- 企业文化 -->
	<section class="sec sec-soft" id="culture">
		<div class="container">
			<div class="sec-head">
				<div class="sec-head-row">
					<h2 class="reveal"><?php echo esc_html( $culture['title'] ); ?></h2>
					<p class="sec-desc reveal" data-delay="1"><?php echo esc_html( $culture['slogan'] ); ?></p>
				</div>
			</div>

			<div class="why-grid">
				<?php
				foreach ( (array) $culture['items'] as $index => $item ) :
					$delay = $index > 0 ? ' data-delay="' . min( $index, 3 ) . '"' : '';
					?>
					<article class="why-item reveal"<?php echo $delay; // phpcs:ignore ?>>
						<span class="why-num"><?php echo esc_html( str_pad( (string) ( $index + 1 ), 2, '0', STR_PAD_LEFT ) ); ?></span>
						<?php echo sudian_icon( $item['icon'] ); // phpcs:ignore ?>
						<h3><?php echo esc_html( $item['title'] ); ?></h3>
						<p><?php echo esc_html( $item['text'] ); ?></p>
					</article>
				<?php endforeach; ?>
			</div>
		</div>
	</section>

	<!-- 荣誉资质 -->
	<section class="sec" id="certs">
		<div class="container">
			<div class="sec-head">
				<div class="sec-head-row">
					<h2 class="reveal"><?php echo esc_html( $certs['title'] ); ?></h2>
				</div>
			</div>

			<div class="cert-grid">
				<?php
				foreach ( (array) $certs['items'] as $index => $cert ) :
					$delay = min( $index % 4, 3 );
					?>
					<a class="cert-card reveal"<?php echo $delay > 0 ? ' data-delay="' . $delay . '"' : ''; // phpcs:ignore ?> href="<?php echo esc_url( $cert['img'] ); ?>">
						<span class="cert-img"><img src="<?php echo esc_url( $cert['img'] ); ?>" alt="<?php echo esc_attr( $cert['name'] ); ?>" loading="lazy"></span>
						<span class="cert-name"><?php echo esc_html( $cert['name'] ); ?></span>
					</a>
				<?php endforeach; ?>
			</div>
		</div>
	</section>

</main>

<?php
get_footer();