<?php
/**
 * 新闻 / 文章详情模板
 *
 * @package Sudian
 */

get_header();

while ( have_posts() ) :
	the_post();

	$cats     = get_the_category();
	$cat_name = ! empty( $cats ) ? $cats[0]->name : '新闻动态';
	?>

	<main class="post-main">

		<header class="post-head">
			<div class="container">
				<?php echo sudian_breadcrumb(); // phpcs:ignore ?>
				<h1 class="post-title"><?php the_title(); ?></h1>
				<div class="post-meta">
					<span><?php echo esc_html( $cat_name ); ?></span>
					<time datetime="<?php echo esc_attr( get_the_date( 'c' ) ); ?>"><?php echo esc_html( get_the_date( 'Y-m-d' ) ); ?></time>
				</div>
			</div>
		</header>

		<article class="container post-body">
			<?php if ( has_post_thumbnail() ) : ?>
				<figure class="post-thumb"><?php the_post_thumbnail( 'large' ); ?></figure>
			<?php endif; ?>

			<div class="post-content">
				<?php the_content(); ?>
			</div>
		</article>

		<?php
		$related = new WP_Query(
			array(
				'post_type'           => 'post',
				'posts_per_page'      => 3,
				'post__not_in'        => array( get_the_ID() ),
				'ignore_sticky_posts' => true,
				'no_found_rows'       => true,
			)
		);

		if ( $related->have_posts() ) :
			?>
			<section class="sec sec-soft post-related">
				<div class="container">
					<div class="sec-head">
						<p class="kicker">READING</p>
						<div class="sec-head-row">
							<h2>相关阅读</h2>
							<a href="<?php echo esc_url( home_url( '/index.php/news/' ) ); ?>" class="link-arrow">全部动态<i class="arw">→</i></a>
						</div>
					</div>
					<div class="news-grid">
						<?php
						while ( $related->have_posts() ) :
							$related->the_post();
							$rcats = get_the_category();
							?>
							<article class="news-card">
								<div class="news-meta"><span><?php echo esc_html( ! empty( $rcats ) ? $rcats[0]->name : '新闻动态' ); ?></span><time><?php echo esc_html( get_the_date( 'Y-m-d' ) ); ?></time></div>
								<h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3>
								<p><?php echo esc_html( sudian_excerpt( 90 ) ); ?></p>
								<a class="news-more" href="<?php the_permalink(); ?>">READ MORE <i class="arw">→</i></a>
							</article>
							<?php
						endwhile;
						wp_reset_postdata();
						?>
					</div>
				</div>
			</section>
			<?php
		endif;
		?>

	</main>

	<?php
endwhile;

get_footer();