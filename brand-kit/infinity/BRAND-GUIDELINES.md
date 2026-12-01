# Infinity brand kit

**Version 2 · For review**  
`infinity-solutions.pro` · Technology services in Afghanistan

[Visual brand sheet](BRAND-KIT.pdf)

[CSS tokens](styles/tokens.css) · [Font CSS](styles/fonts.css) · [CSS Modules guide](../CSS-MODULES.md)

## Colors

| Color | Hex | Use |
|---|---|---|
| Loop deep blue | `#243672` | Headings and strong brand surfaces |
| Loop blue | `#357ABF` | Illustrations and accents |
| Loop cyan | `#3FBAEB` | Highlights with ink text when a label is needed |
| Action blue | `#1E5FA8` | Buttons with white labels, links, and focus indicators |
| Ink | `#101B30` | Main text |
| Slate | `#415571` | Secondary text |
| Ice | `#F0F7FC` | Alternate section backgrounds |
| Divider | `#CCDCE9` | Decorative rules and card borders |
| White | `#FFFFFF` | Main surface and logo background |

The loop colors were sampled in sRGB using the supplied JPEG's embedded CMYK profile. Deep blue on white gives 11.38:1 contrast. White on action blue gives 6.45:1. Ink on cyan gives 7.72:1. Use action blue for standard text links and controls with white labels. [WCAG text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)

## Typography

| Language | Headings | Body and interface |
|---|---|---|
| English | Space Grotesk 700, up to 60 px for the Home headline with fluid sizing on mobile | Inter 400 for body and 600 for actions. Start with 16–18 px body at 1.55 line height. |
| Dari and Pashto | Noto Naskh Arabic 600, up to 60 px for the Home headline with fluid sizing on mobile | Noto Naskh Arabic 400 for body and 600 for actions. Start with 18–20 px body at 1.75 line height. |

Use right-to-left reading order and start alignment for Dari and Pashto. Keep natural letter spacing for joined script. Give form controls extra vertical space for dots and ascenders. Check lines that combine English domains, email addresses, phone numbers, and local-script text.

Infinity shares the licensed [Space Grotesk and Inter definitions](../automex/styles/fonts.css) with Automex. The local [Noto Naskh Arabic font](fonts/noto-naskh-arabic.woff2) and [OFL license](fonts/noto-naskh-arabic-OFL.txt) cover Dari and Pashto. The visual sheet shows headings and body copy in both local languages.

Start each section with its heading. Follow the [shared rule on eyebrow labels](../BRAND-GUIDELINES.md).

## Logo and website files

| File | Where to use it |
|---|---|
| [Full stacked logo](assets/logo-full.png) | About pages, larger brand placements, and white backgrounds. Retains the original loop, pixels, and wordmark. |
| [Horizontal logo](assets/logo-header.webp) | White website header and footer. Combines the original loop and wordmark side by side. |
| [Dark-surface logo](assets/logo-on-dark.webp) | Header or footer on dark surfaces. The horizontal artwork sits on an opaque white panel. |
| [Brand mark](assets/brand-mark.png) | The loop and pixel detail on white for small brand placements. |
| [Browser favicon](assets/favicon.ico) | Browser tab icon. Includes 16, 32, and 48 px sizes. |
| [Apple touch icon](assets/apple-touch-icon.png) | 180 × 180 px Apple home screen icon. |
| [Square icon](assets/icon-512.png) | 512 × 512 px brand tile for profiles and other square placements. |
| [Social preview](assets/social-preview.jpg) | 1200 × 630 px default Open Graph image for sharing the website. |

Start at 140 px of visible width for the stacked logo and approximately 160 px for the horizontal header logo. Leave at least one quarter of the loop symbol's height around larger placements. Include the pixel detail when measuring the bounds. Keep the logo's original orientation in right-to-left layouts. Use the white-backed variants for predictable rendering.

The supplied `infinity.jpg` was the source for these exports.
