# Shared look for every scene. The plot is confined to the `plot` zone in brand.yaml:
# the margins below are computed from that box, so ggplot never draws into the
# header, caption or app-UI areas. Scene titles/subtitles are NOT drawn by ggplot;
# they are rendered as a measured header card. ggplot's own title slot is used only for a
# short, dynamic state label, e.g. labs(title = "{closest_state}").

px_to_pt <- function(px, res = 150) px / res * 72

theme_koshish <- function(brand, family = "sans", base_size = 21) {
  col <- brand$colors
  W <- brand$video$width
  H <- brand$video$height
  box <- unlist(brand$layout$plot)          # left, top, right, bottom (px)
  ggplot2::theme_minimal(base_size = base_size, base_family = family) +
    ggplot2::theme(
      plot.background  = ggplot2::element_rect(fill = col$bg, colour = NA),
      panel.background = ggplot2::element_rect(fill = col$bg, colour = NA),
      panel.grid.major = ggplot2::element_line(colour = col$grid, linewidth = 0.4),
      panel.grid.minor = ggplot2::element_blank(),
      text         = ggplot2::element_text(colour = col$fg, family = family),
      axis.text    = ggplot2::element_text(colour = col$muted, size = ggplot2::rel(0.7)),
      axis.title   = ggplot2::element_text(colour = col$muted, size = ggplot2::rel(0.8)),
      # state label (one short line), e.g. "{closest_state}"
      plot.title   = ggplot2::element_text(size = ggplot2::rel(0.95), face = "bold", colour = col$accent1,
                                           hjust = 0, margin = ggplot2::margin(b = 12)),
      plot.subtitle = ggplot2::element_blank(),
      plot.title.position = "plot",
      legend.position = "top",
      legend.justification = "left",
      legend.title = ggplot2::element_blank(),
      legend.text  = ggplot2::element_text(size = ggplot2::rel(0.8), colour = col$fg),
      legend.key   = ggplot2::element_rect(fill = col$bg, colour = NA),
      plot.margin  = ggplot2::margin(
        t = px_to_pt(box[2]), r = px_to_pt(W - box[3]),
        b = px_to_pt(H - box[4]), l = px_to_pt(box[1])
      )
    )
}

# Switch off all grid lines and axis text (for heatmaps, schematic scenes)
theme_bare <- function() {
  ggplot2::theme(panel.grid.major = ggplot2::element_blank(),
                 panel.grid.minor = ggplot2::element_blank(),
                 axis.text = ggplot2::element_blank())
}

# Three-colour palette used by scenes for groups (e.g. cell types)
koshish_palette <- function(brand) {
  unname(c(brand$colors$accent1, brand$colors$accent2, brand$colors$accent3))
}

# Keep in-panel labels inside the panel: clamp label positions to the axis limits
clamp <- function(v, lim, pad = 0.3) pmin(pmax(v, lim[1] + pad), lim[2] - pad)

# Kept for backwards compatibility with older scenes
wrap_txt <- function(x, width = 26) {
  if (is.null(x)) return(NULL)
  paste(strwrap(x, width = width), collapse = "\n")
}
