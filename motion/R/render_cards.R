# Render transparent PNG text cards that FFmpeg overlays on the video.
# Every card is confined to a zone from brand.yaml `layout`, and every string is
# measured on the real device (ragg + textshaping, so Devanagari is measured correctly):
#   1. wrap to the zone width   2. shrink the font until it fits   3. only then truncate with "..."
# A JSON fit report is written so the build can warn about shrunk or shortened text.
#
# kinds: brand (name + tagline) | header (scene title + subtitle) | caption | title (cover) | guides
#   Rscript --vanilla motion/R/render_cards.R job.json

suppressPackageStartupMessages({
  library(grid)
  library(jsonlite)
})

args <- commandArgs(trailingOnly = TRUE)
job <- fromJSON(args[1], simplifyDataFrame = FALSE)
this_file <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])
source(file.path(dirname(normalizePath(this_file)), "fonts.R"))

brand <- job$brand
col <- brand$colors
W <- brand$video$width
H <- brand$video$height
L <- lapply(brand$layout, unlist)    # zone -> c(left, top, right, bottom)
RES <- 150
report <- list()

fam_cache <- list()
fam <- function(lang) {
  if (is.null(fam_cache[[lang]])) fam_cache[[lang]] <<- pick_family(lang, brand)
  fam_cache[[lang]]
}
alpha <- function(hex, a) grDevices::adjustcolor(hex, alpha.f = a)
pt_px <- function(pt) pt / 72 * RES

# ---- measuring ---------------------------------------------------------------------------
text_w <- function(s, gp) convertWidth(grobWidth(textGrob(s, gp = gp)), "in", valueOnly = TRUE) * RES

wrap_measured <- function(text, gp, max_w) {
  words <- strsplit(trimws(text), "\\s+")[[1]]
  lines <- character(0)
  cur <- ""
  for (w in words) {
    cand <- if (nzchar(cur)) paste(cur, w) else w
    if (nzchar(cur) && text_w(cand, gp) > max_w) {
      lines <- c(lines, cur)
      cur <- w
    } else {
      cur <- cand
    }
  }
  c(lines, cur)
}

# Fit `text` into a max_w x max_h pixel box. Returns lines, size and status (ok/shrunk/truncated).
fit_text <- function(text, family, face = "plain", max_w, max_h, size_max, size_min,
                     max_lines, lh = 1.15, where = "") {
  if (is.null(text) || !nzchar(trimws(text))) return(list(lines = character(0), size = size_max, h = 0))
  for (size in seq(size_max, size_min, by = -0.5)) {
    gp <- gpar(fontfamily = family, fontface = face, fontsize = size)
    lines <- wrap_measured(text, gp, max_w)
    h <- length(lines) * pt_px(size) * lh
    widest <- max(vapply(lines, text_w, numeric(1), gp = gp))
    if (length(lines) <= max_lines && h <= max_h && widest <= max_w) {
      status <- if (size < size_max) "shrunk" else "ok"
      if (status != "ok") report[[length(report) + 1]] <<- list(where = where, status = status, size = size, text = text)
      return(list(lines = lines, size = size, h = h))
    }
  }
  # still too long at the smallest size: keep max_lines and shorten the last one
  size <- size_min
  gp <- gpar(fontfamily = family, fontface = face, fontsize = size)
  lines <- wrap_measured(text, gp, max_w)
  n <- max(1, min(max_lines, floor(max_h / (pt_px(size) * lh))))
  lines <- lines[seq_len(min(n, length(lines)))]
  last <- lines[length(lines)]
  while (nchar(last) > 1 && text_w(paste0(last, "…"), gp) > max_w) last <- substr(last, 1, nchar(last) - 1)
  lines[length(lines)] <- paste0(trimws(last), "…")
  report[[length(report) + 1]] <<- list(where = where, status = "truncated", size = size, text = text)
  list(lines = lines, size = size, h = length(lines) * pt_px(size) * lh)
}

# grid helpers in pixel coordinates (origin top-left)
gx <- function(px) unit(px / W, "npc")
gy <- function(px, h = H) unit(1 - px / h, "npc")

draw_lines <- function(fit, x_px, top_px, family, face, colour, just = "left", h = H, lh = 1.15) {
  if (!length(fit$lines)) return(invisible())
  grid.text(paste(fit$lines, collapse = "\n"), x = gx(x_px), y = gy(top_px, h),
            just = c(just, "top"),
            gp = gpar(fontfamily = family, fontface = face, fontsize = fit$size, col = colour, lineheight = lh))
}

open_card <- function(file, height = H) {
  ragg::agg_png(file, width = W, height = height, res = RES, background = "transparent")
  grid.newpage()
}

# ---- cards -------------------------------------------------------------------------------
draw_brand <- function(card) {
  b <- L$brand
  open_card(card$file)
  bw <- b[3] - b[1]
  name <- fit_text(brand$name, fam("en"), "bold", bw, 60, 17, 12, 1, where = "brand name")
  draw_lines(name, b[1], b[2], fam("en"), "bold", col$accent1)
  y <- b[2] + name$h + 6
  tag <- fit_text(card$text, fam(card$lang), "plain", bw, b[4] - y, 11, 8, 2, where = "tagline")
  draw_lines(tag, b[1], y, fam(card$lang), "plain", col$muted)
  y <- y + tag$h + 4
  if (!is.null(brand$handle) && nzchar(brand$handle) && y < b[4]) {
    hd <- fit_text(brand$handle, fam("en"), "plain", bw, b[4] - y, 10, 8, 1, where = "handle")
    draw_lines(hd, b[1], y, fam("en"), "plain", col$muted)
  }
  invisible(dev.off())
}

draw_header <- function(card) {
  b <- L$header
  bw <- b[3] - b[1]
  bh <- b[4] - b[2]
  open_card(card$file)
  f <- fam(card$lang)
  title <- fit_text(card$title, f, "bold", bw, bh * 0.62, 32, 22, 2, lh = 1.08,
                    where = paste(card$scene, "title"))
  draw_lines(title, b[1], b[2], f, "bold", col$fg, lh = 1.08)
  gap <- if (length(title$lines)) 18 else 0
  y <- b[2] + title$h + gap
  sub <- fit_text(card$subtitle, f, "plain", bw, b[4] - y, 19, 13, 2, lh = 1.18,
                  where = paste(card$scene, "subtitle"))
  draw_lines(sub, b[1], y, f, "plain", col$muted, lh = 1.18)
  invisible(dev.off())
}

draw_caption <- function(card) {
  b <- L$caption
  bw <- b[3] - b[1]
  bh <- b[4] - b[2]
  pad_x <- 34
  pad_y <- 22
  ragg::agg_png(card$file, width = W, height = bh, res = RES, background = "transparent")
  grid.newpage()
  grid.roundrect(x = gx(b[1] + bw / 2), y = unit(0.5, "npc"), width = unit(bw / W, "npc"),
                 height = unit(1, "npc") - unit(4, "points"), r = unit(0.12, "snpc"),
                 gp = gpar(fill = alpha(col$caption_bg, 0.86), col = alpha(col$accent1, 0.55), lwd = 1.2))
  f <- fam(card$lang)
  fit <- fit_text(card$text, f, "plain", bw - 2 * pad_x, bh - 2 * pad_y, 20, 14, 2, lh = 1.15,
                  where = "caption")
  if (length(fit$lines)) {
    grid.text(paste(fit$lines, collapse = "\n"), x = gx(b[1] + bw / 2), y = unit(0.5, "npc"),
              gp = gpar(fontfamily = f, fontsize = fit$size, col = col$fg, lineheight = 1.15))
  }
  invisible(dev.off())
}

draw_title <- function(card) {
  b <- L$header
  bw <- b[3] - b[1]
  open_card(card$file)
  f <- fam(card$lang)
  fit <- fit_text(card$text, f, "bold", bw - 60, 520, 40, 24, 3, lh = 1.1, where = "cover title")
  top <- H * 0.42 - fit$h / 2
  grid.rect(x = gx(W / 2), y = gy(top - 40), width = unit(bw / W, "npc"),
            height = unit((fit$h + 80) / H, "npc"), just = c("centre", "top"),
            gp = gpar(fill = alpha(col$bg, 0.8), col = NA))
  draw_lines(fit, W / 2, top, f, "bold", col$fg, just = "centre", lh = 1.1)
  invisible(dev.off())
}

draw_guides <- function(card) {
  open_card(card$file)
  cols <- c(brand = col$accent3, header = col$accent1, plot = col$fg, caption = col$accent2)
  for (z in names(L)) {
    b <- L[[z]]
    grid.rect(x = gx(b[1]), y = gy(b[2]), width = unit((b[3] - b[1]) / W, "npc"),
              height = unit((b[4] - b[2]) / H, "npc"), just = c("left", "top"),
              gp = gpar(fill = NA, col = cols[[z]] %||% col$fg, lwd = 2, lty = 2))
    grid.text(z, x = gx(b[3] - 6), y = gy(b[2] + 6), just = c("right", "top"),
              gp = gpar(fontsize = 9, col = cols[[z]] %||% col$fg))
  }
  # areas the apps cover
  grid.rect(x = gx(0), y = gy(L$caption[4]), width = unit(1, "npc"),
            height = unit((H - L$caption[4]) / H, "npc"), just = c("left", "top"),
            gp = gpar(fill = alpha("#FF0000", 0.10), col = NA))
  grid.text("app UI (keep empty)", x = gx(W / 2), y = gy((L$caption[4] + H) / 2),
            gp = gpar(fontsize = 10, col = alpha("#FF6B6B", 0.9)))
  invisible(dev.off())
}

`%||%` <- function(a, b) if (is.null(a)) b else a

for (card in job$cards) {
  switch(card$kind,
         brand   = draw_brand(card),
         header  = draw_header(card),
         caption = draw_caption(card),
         title   = draw_title(card),
         guides  = draw_guides(card),
         stop("unknown card kind: ", card$kind))
}
if (!is.null(job$report)) writeLines(toJSON(report, auto_unbox = TRUE, pretty = TRUE), job$report, useBytes = TRUE)
cat("wrote", length(job$cards), "cards\n")
