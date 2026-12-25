<?php
/**
 * 通用内页模板
 *
 * 作用：接管所有没有单独定制的「页面」——
 *   检测中心 / 电缆桥架 / 光伏支架 / 安全工器具 / 金属与非金属材料 /
 *   新闻动态 / 联系我们 / 报告查询 …
 *
 * 原则：内容还是页面自己的（Elementor 或经典编辑器输出），本模板只负责
 *   1) 统一深色页头（英文小标 + 大标题 + 面包屑）
 *   2) 统一正文容器与排印（见 theme.css「内页：通用」段）
 *   3) 统一底部 CTA
 * 所以改内页文字仍然去后台改页面，不需要动这个文件。
 *
 * @package Sudian
 */

defined( 'ABSPATH' ) || exit;

get_header();

$sudian_page_id = get_queried_object_id();
$sudian_slug    = urldecode( (string) get_post_field( 'post_name', $sudian_page_id ) );
$sudian_meta    = sudian_cfg( 'pages_meta.' . $sudian_slug, array() );

$sudian_en = ( is_array( $sudian_meta ) && ! empty( $sudian_meta['en'] ) )
	? $sudian_meta['en']
	: sudian_cfg( 'brand.sub_en', 'SUDIAN QUALITY INSPECTION' );

$sudian_title   = get_the_title( $sudian_page_id );
$sudian_thumb   = get_the_post_thumbnail_url( $sudian_page_id, 'full' );
$sudian_contact = sudian_cfg( 'contact', array() );
?>

<main class="page-generic">

	<!-- 统一页头：有特色图用图，没有就用统一深色底 -->
	<section class="page-hero<?php echo $sudian_thumb ? '' : ' page-hero--flat'; ?>">
		<?php if ( $sudian_thumb ) : ?>
			<div class="page-hero-bg" style="background-image:url('<?php echo esc_url( $sudian_thumb ); ?>')"></div>
			<div class="page-hero-veil"></div>
		<?php endif; ?>
		<div class="container page-hero-inner">
			<p class="kicker kicker-light reveal"><?php echo esc_html( $sudian_en ); ?></p>
			<h1 class="reveal" data-delay="1"><?php echo esc_html( $sudian_title ); ?></h1>
			<nav class="page-crumb reveal" data-delay="2">
				<a href="<?php echo esc_url( home_url( '/' ) ); ?>">首页</a>
				<i>/</i>
				<span><?php echo esc_html( $sudian_title ); ?></span>
			</nav>
		</div>
	</section>

	<!-- 正文：内容由页面自己提供（多数页面已自带 CTA 区块，这里不再重复输出） -->
	<div class="page-body">
		<div class="entry">
			<?php
			while ( have_posts() ) :
				the_post();
				the_content();
			endwhile;
			?>
		</div>
	</div>

</main>

<?php
get_footer();