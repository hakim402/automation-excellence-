# Automex brand kit

**Version 2 · For review**  
`automex.tech` · International technology services

[Visual brand sheet](BRAND-KIT.pdf)

[CSS tokens](styles/tokens.css) · [Font CSS](styles/fonts.css) · [CSS Modules guide](../CSS-MODULES.md)

## Colors

| Color | Hex | Use |
|---|---|---|
| Logo navy | `#0B2545` | Headings, navigation, and strong brand surfaces |
| Logo red | `#C9341A` | Primary actions with white labels, and small accents |
| Slate | `#43576D` | Body copy and secondary text |
| Mist | `#F3F6FA` | Alternate section backgrounds |
| Divider | `#D7E1EB` | Decorative rules and card borders |
| White | `#FFFFFF` | Main surface and logo background |

The navy and red come from the supplied logo. Navy on white gives 15.39:1 contrast and white on red gives 5.26:1. Slate on mist gives 6.86:1. Use navy for a control boundary or focus indicator where the light divider is too subtle. [WCAG text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)

## Typography

| Role | Typeface | Starting size |
|---|---|---|
| Main headline | Space Grotesk 700 | 48–64 px desktop, 34–40 px mobile |
| Section headings | Space Grotesk 600–700 | 28–36 px desktop, 24–30 px mobile |
| Body and interface | Inter 400 for body, 600 for actions | 16–18 px body with 1.55 line height, 14–16 px controls |

The `fonts/` folder contains [Space Grotesk](fonts/space-grotesk.woff2) and [Inter](fonts/inter.woff2) as Latin WOFF2 files, with an OFL license for each family. [Space Grotesk upstream](https://github.com/floriankarsten/space-grotesk) · [Inter upstream](https://rsms.me/inter/)

## Logo and website files

| File | Where to use it |
|---|---|
| [Full stacked logo](assets/logo-full.png) | About pages, larger brand placements, and light backgrounds. Retains the original A, divider, and wordmark. |
| [Horizontal logo](assets/logo-header.webp) | Light website header and footer. Combines the original A and wordmark side by side. |
| [Dark-surface logo](assets/logo-on-dark.webp) | Header or footer on dark surfaces. The horizontal artwork sits on an opaque white panel. |
| [Brand mark](assets/brand-mark.png) | A-only artwork with transparency for small brand placements. |
| [Browser favicon](assets/favicon.ico) | Browser tab icon. Includes 16, 32, and 48 px sizes. |
| [Apple touch icon](assets/apple-touch-icon.png) | 180 × 180 px Apple home screen icon. |
| [Square icon](assets/icon-512.png) | 512 × 512 px brand tile for profiles and other square placements. |
| [Social preview](assets/social-preview.jpg) | 1200 × 630 px default Open Graph image for sharing the website. |

Start at 120 px of visible width for the stacked logo and approximately 144 px for the horizontal header logo. Keep at least one quarter of the A symbol's height in clear space around larger placements. Preserve the artwork proportions and color. Check readability at the final mobile header size.

The [Home header treatment](../../designs/public-website/README.md#reuse-the-home-design-patterns) uses the horizontal logo in white over the navy hero.

The supplied `automex.png` was the source for these exports.
