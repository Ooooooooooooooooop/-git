<?php
/**
 * 首页模板
 *
 * 由子主题接管首页版式；内容取自 inc/config.php 与最新新闻。
 *
 * @package Sudian
 */

get_header();

$hero     = sudian_cfg( 'hero', array() );
$contact  = sudian_cfg( 'contact', array() );
$services = sudian_cfg( 'services.items', array() );
$news_cfg = sudian_cfg( 'news', array() );
?>

<main id="top">

	<!-- 首屏 -->
	<section class="hero">
		<div class="hero-bg" style="background-image:url('<?php echo esc_url( $hero['image'] ); ?>')"></div>
		<div class="hero-veil"></div>
		<div class="container hero-inner">
			<p class="kicker kicker-light reveal"><?php echo esc_html( $hero['kicker'] ); ?></p>
			<h1 class="reveal" data-delay="1"><?php echo wp_kses_post( $hero['title'] ); ?></h1>
			<p class="hero-sub reveal" data-delay="2"><?php echo esc_html( $hero['sub'] ); ?></p>
			<div class="hero-actions reveal" data-delay="3">
				<?php if ( ! empty( $hero['btn3']['label'] ) ) : ?>
					<a class="btn btn-light" href="<?php echo esc_url( home_url( $hero['btn3']['url'] ) ); ?>"><?php echo esc_html( $hero['btn3']['label'] ); ?><i class="arw">→</i></a>
				<?php endif; ?>
				<a class="btn btn-ghost-light" href="<?php echo esc_url( sudian_anchor( $hero['btn1']['url'] ) ); ?>"><?php echo esc_html( $hero['btn1']['label'] ); ?><i class="arw">→</i></a>
				<a class="btn btn-ghost-light" href="<?php echo esc_url( sudian_anchor( $hero['btn2']['url'] ) ); ?>"><?php echo esc_html( $hero['btn2']['label'] ); ?></a>
			</div>
		</div>

		<div class="hero-stats">
			<div class="container stats-grid reveal">
				<?php foreach ( (array) $hero['stats'] as $stat ) : ?>
					<div class="stat">
						<b><?php echo wp_kses_post( str_replace( '+', '<sup>+</sup>', esc_html( $stat['num'] ) ) ); ?></b>
						<span><?php echo esc_html( $stat['label'] ); ?></span>
					</div>
				<?php endforeach; ?>
			</div>
		</div>
	</section>

	<!-- 为什么选择我们 -->
	<section class="sec" id="why">
		<div class="container">
			<div class="sec-head">
				<p class="kicker reveal">WHY CHOOSE US</p>
				<div class="sec-head-row">
					<h2 class="reveal"><?php echo wp_kses_post( sudian_cfg( 'why.title' ) ); ?></h2>
					<p class="sec-desc reveal" data-delay="1"><?php echo esc_html( sudian_cfg( 'why.desc' ) ); ?></p>
				</div>
			</div>

			<div class="why-grid">
				<?php
				foreach ( (array) sudian_cfg( 'why.items', array() ) as $index => $item ) :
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

	<!-- 关于我们 -->
	<section class="sec sec-soft" id="about">
		<div class="container about-grid">
			<div class="about-media reveal">
				<img src="<?php echo esc_url( sudian_cfg( 'about.image' ) ); ?>" alt="<?php echo esc_attr( sudian_cfg( 'brand.name' ) ); ?>检测实验室">
				<div class="about-badge">
					<b><?php echo esc_html( sudian_cfg( 'about.badge.num' ) ); ?></b>
					<span><?php echo wp_kses_post( sudian_cfg( 'about.badge.text' ) ); ?></span>
				</div>
			</div>

			<div class="about-body">
				<p class="kicker reveal">ABOUT US</p>
				<h2 class="reveal"><?php echo esc_html( sudian_cfg( 'about.title' ) ); ?></h2>

				<?php
				$delay = 1;
				foreach ( (array) sudian_cfg( 'about.paras', array() ) as $para ) :
					?>
					<p class="reveal" data-delay="<?php echo esc_attr( $delay ); ?>"><?php echo esc_html( $para ); ?></p>
					<?php
					$delay++;
				endforeach;
				?>

				<div class="about-stats reveal" data-delay="3">
					<?php foreach ( (array) sudian_cfg( 'about.stats', array() ) as $stat ) : ?>
						<div>
							<b><?php echo wp_kses_post( str_replace( '+', '<sup>+</sup>', esc_html( $stat['num'] ) ) ); ?></b>
							<span><?php echo esc_html( $stat['label'] ); ?></span>
						</div>
					<?php endforeach; ?>
				</div>

				<a href="<?php echo esc_url( sudian_anchor( sudian_cfg( 'about.link.url' ) ) ); ?>" class="link-arrow reveal" data-delay="4"><?php echo esc_html( sudian_cfg( 'about.link.label' ) ); ?><i class="arw">→</i></a>
			</div>
		</div>
	</section>

	<!-- 检测服务 -->
	<section class="sec" id="services">
		<div class="container">
			<div class="sec-head">
				<p class="kicker reveal">SERVICES</p>
				<div class="sec-head-row">
					<h2 class="reveal"><?php echo esc_html( sudian_cfg( 'services.title' ) ); ?></h2>
					<p class="sec-desc reveal" data-delay="1"><?php echo esc_html( sudian_cfg( 'services.desc' ) ); ?></p>
				</div>
			</div>

			<div class="svc-grid">
				<?php
				foreach ( $services as $index => $service ) :
					$delay = $index > 0 ? ' data-delay="' . min( $index, 3 ) . '"' : '';
					?>
					<a class="svc-card reveal"<?php echo $delay; // phpcs:ignore ?> href="<?php echo esc_url( $service['url'] ); ?>">
						<div class="svc-img"><img src="<?php echo esc_url( $service['img'] ); ?>" alt="<?php echo esc_attr( $service['title'] ); ?>检测" loading="lazy"></div>
						<div class="svc-info">
							<span class="svc-idx"><?php echo esc_html( str_pad( (string) ( $index + 1 ), 2, '0', STR_PAD_LEFT ) ); ?></span>
							<h3><?php echo esc_html( $service['title'] ); ?></h3>
							<p><?php echo esc_html( $service['desc'] ); ?></p>
							<i class="arw">→</i>
						</div>
					</a>
				<?php endforeach; ?>
			</div>
		</div>
	</section>

	<!-- 资质能力 -->
	<section class="qual" id="qual">
		<div class="container qual-grid">
			<div class="qual-main">
				<p class="kicker kicker-light reveal">QUALIFICATION</p>
				<h2 class="reveal"><?php echo wp_kses_post( sudian_cfg( 'qual.title' ) ); ?></h2>
				<p class="reveal" data-delay="1"><?php echo esc_html( sudian_cfg( 'qual.text' ) ); ?></p>
				<a class="btn btn-light reveal" data-delay="2" href="<?php echo esc_url( sudian_anchor( sudian_cfg( 'qual.btn.url' ) ) ); ?>"><?php echo esc_html( sudian_cfg( 'qual.btn.label' ) ); ?><i class="arw">→</i></a>
			</div>

			<ul class="qual-list">
				<?php
				foreach ( (array) sudian_cfg( 'qual.items', array() ) as $index => $item ) :
					$delay = $index > 0 ? ' data-delay="' . min( $index, 2 ) . '"' : '';
					?>
					<li class="reveal"<?php echo $delay; // phpcs:ignore ?>>
						<b><?php echo esc_html( str_pad( (string) ( $index + 1 ), 2, '0', STR_PAD_LEFT ) ); ?></b>
						<div>
							<h4><?php echo esc_html( $item['title'] ); ?></h4>
							<p><?php echo esc_html( $item['text'] ); ?></p>
						</div>
					</li>
				<?php endforeach; ?>
			</ul>
		</div>
	</section>

	<!-- 新闻中心 -->
	<section class="sec" id="news">
		<div class="container">
			<div class="sec-head">
				<p class="kicker reveal">NEWS</p>
				<div class="sec-head-row">
					<h2 class="reveal"><?php echo esc_html( $news_cfg['title'] ); ?></h2>
					<a href="<?php echo esc_url( home_url( '/index.php/news/' ) ); ?>" class="link-arrow reveal" data-delay="1">全部动态<i class="arw">→</i></a>
				</div>
			</div>

			<div class="news-grid">
				<?php
				$news_query = new WP_Query(
					array(
						'post_type'           => 'post',
						'posts_per_page'      => 3,
						'ignore_sticky_posts' => true,
						'no_found_rows'       => true,
					)
				);

				if ( $news_query->have_posts() ) :
					$index = 0;
					while ( $news_query->have_posts() ) :
						$news_query->the_post();
						$delay     = $index > 0 ? ' data-delay="' . min( $index, 2 ) . '"' : '';
						$cats      = get_the_category();
						$cat_name  = ! empty( $cats ) ? $cats[0]->name : '公司动态';
						?>
						<article class="news-card reveal"<?php echo $delay; // phpcs:ignore ?>>
							<div class="news-meta"><span><?php echo esc_html( $cat_name ); ?></span><time><?php echo esc_html( get_the_date( 'Y-m-d' ) ); ?></time></div>
							<h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3>
							<p><?php echo esc_html( sudian_excerpt( 110 ) ); ?></p>
							<a class="news-more" href="<?php the_permalink(); ?>">READ MORE <i class="arw">→</i></a>
						</article>
						<?php
						$index++;
					endwhile;
					wp_reset_postdata();
				else :
					$fallback = array(
						array(
							'cat'   => '公司动态',
							'date'  => '2026-05-20',
							'title' => '江苏苏电质量检测顺利通过 CMA 资质认定',
							'text'  => '经江苏省市场监督管理局审查，公司正式获得检验检测机构资质认定证书，检测能力与质量管理体系获得权威认可。',
						),
						array(
							'cat'   => '能力建设',
							'date'  => '2026-04-08',
							'title' => '金属材料力学性能检测能力完成扩项',
							'text'  => '新增拉伸、弯曲与硬度等项目，覆盖常用金属材料及焊接接头的力学性能评价，进一步补齐材料检测链条。',
						),
						array(
							'cat'   => '行业资讯',
							'date'  => '2026-03-18',
							'title' => '光伏支架检测要点：镀层厚度与承载性能',
							'text'  => '光伏支架长期暴露于户外环境，镀层厚度、盐雾性能与承载能力直接关系到电站全生命周期的安全与收益。',
						),
					);
					foreach ( $fallback as $index => $item ) :
						$delay = $index > 0 ? ' data-delay="' . min( $index, 2 ) . '"' : '';
						?>
						<article class="news-card reveal"<?php echo $delay; // phpcs:ignore ?>>
							<div class="news-meta"><span><?php echo esc_html( $item['cat'] ); ?></span><time><?php echo esc_html( $item['date'] ); ?></time></div>
							<h3><a href="<?php echo esc_url( home_url( '/index.php/news/' ) ); ?>"><?php echo esc_html( $item['title'] ); ?></a></h3>
							<p><?php echo esc_html( $item['text'] ); ?></p>
							<a class="news-more" href="<?php echo esc_url( home_url( '/index.php/news/' ) ); ?>">READ MORE <i class="arw">→</i></a>
						</article>
						<?php
					endforeach;
				endif;
				?>
			</div>
		</div>
	</section>

	<!-- 联系我们 -->
	<section class="cta" id="contact">
		<div class="container cta-grid">
			<div class="cta-main">
				<p class="kicker reveal">CONTACT</p>
				<h2 class="reveal"><?php echo wp_kses_post( sudian_cfg( 'cta.title' ) ); ?></h2>
				<p class="reveal" data-delay="1"><?php echo esc_html( sudian_cfg( 'cta.text' ) ); ?></p>
			</div>
			<div class="cta-side reveal" data-delay="2">
				<a class="cta-tel" href="tel:<?php echo esc_attr( $contact['phone_raw'] ); ?>"><?php echo esc_html( $contact['phone'] ); ?></a>
				<p class="cta-note"><?php echo esc_html( $contact['hours'] ); ?></p>
				<div class="cta-lines">
					<a href="mailto:<?php echo esc_attr( $contact['email'] ); ?>"><span>邮箱</span><?php echo esc_html( $contact['email'] ); ?></a>
					<p><span>地址</span><?php echo wp_kses_post( $contact['address'] ); ?></p>
				</div>
			</div>
		</div>
	</section>

</main>

<?php
get_footer();