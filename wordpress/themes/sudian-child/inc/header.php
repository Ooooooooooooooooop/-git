<?php
/**
 * 站点头部（由 wp_body_open 输出，替代 Astra 页头）
 *
 * @package Sudian
 */

defined( 'ABSPATH' ) || exit;

/**
 * 输出主导航
 *
 * @param string $class 外层 class。
 * @param int    $depth 层级深度，0 为不限。
 */
function sudian_nav( $class = 'nav', $depth = 0 ) {
	$args = array(
		'theme_location' => 'primary',
		'container'      => false,
		'menu_class'     => 'nav-list',
		'depth'          => $depth,
		'fallback_cb'    => false,
	);

	echo '<nav class="' . esc_attr( $class ) . '" aria-label="主导航">';

	if ( has_nav_menu( 'primary' ) ) {
		wp_nav_menu( $args );
	} else {
		$items = sudian_default_menu();
		echo '<ul class="nav-list">';

		foreach ( $items as $item ) {
			$children = ! empty( $item['children'] ) ? $item['children'] : array();
			$li_class = $children ? 'menu-item has-sub' : 'menu-item';
			$is_home  = ( home_url( '/' ) === $item['url'] && is_front_page() );

			printf(
				'<li class="%1$s%2$s"><a href="%3$s">%4$s</a>',
				esc_attr( $li_class ),
				$is_home ? ' current-menu-item' : '',
				esc_url( $item['url'] ),
				esc_html( $item['label'] )
			);

			if ( $children ) {
				echo '<div class="sub">';
				$i = 0;
				foreach ( $children as $child ) {
					$i++;
					printf(
						'<a href="%1$s"><span>%2$s</span>%3$s</a>',
						esc_url( $child['url'] ),
						esc_html( str_pad( (string) $i, 2, '0', STR_PAD_LEFT ) ),
						esc_html( $child['label'] )
					);
				}
				echo '</div>';
			}

			echo '</li>';
		}

		echo '</ul>';
	}

	echo '</nav>';
}

/**
 * 渲染站点页头与移动端抽屉
 */
function sudian_render_header() {
	static $done = false;

	if ( $done ) {
		return;
	}
	$done = true;

	$phone   = sudian_cfg( 'contact.phone' );
	$tel     = sudian_cfg( 'contact.phone_raw' );
	$email   = sudian_cfg( 'contact.email' );
	$logo    = sudian_cfg( 'brand.logo' );
	$name    = sudian_cfg( 'brand.name' );
	$name_en = sudian_cfg( 'brand.name_en' );
	?>
	<header class="site-header" id="siteHeader">
		<div class="hdr-inner container">
			<a class="brand" href="<?php echo esc_url( home_url( '/' ) ); ?>">
				<img src="<?php echo esc_url( $logo ); ?>" alt="<?php echo esc_attr( $name ); ?>" class="brand-mark">
				<span class="brand-text">
					<strong><?php echo esc_html( $name ); ?></strong>
					<em><?php echo esc_html( $name_en ); ?></em>
				</span>
			</a>

			<?php sudian_nav( 'nav', 0 ); ?>

			<div class="hdr-right">
				<a class="hdr-tel" href="tel:<?php echo esc_attr( $tel ); ?>">
					<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 10.8c1.2 2.4 3.2 4.4 5.6 5.6l1.9-1.9c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.5.6.6 0 1 .4 1 1V19c0 .6-.4 1-1 1-8.3 0-15-6.7-15-15 0-.6.4-1 1-1h3.1c.6 0 1 .4 1 1 0 1.2.2 2.4.6 3.5.1.4 0 .8-.2 1l-1.9 2Z"/></svg>
					<?php echo esc_html( $phone ); ?>
				</a>
				<a class="btn btn-primary btn-sm" href="<?php echo esc_url( sudian_anchor( 'contact' ) ); ?>">委托检测</a>
				<button class="burger" id="burger" aria-label="打开菜单" aria-expanded="false"><span></span><span></span></button>
			</div>
		</div>
	</header>

	<div class="mnav" id="mnav">
		<?php sudian_nav( 'mnav-nav', 1 ); ?>
		<div class="mnav-foot">
			<a href="tel:<?php echo esc_attr( $tel ); ?>"><?php echo esc_html( $phone ); ?></a>
			<a href="mailto:<?php echo esc_attr( $email ); ?>"><?php echo esc_html( $email ); ?></a>
		</div>
	</div>
	<?php
}