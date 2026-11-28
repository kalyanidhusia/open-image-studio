# Render one scene to a silent MP4 of an exact length.
#   Rscript --vanilla motion/R/render_scene.R job.json
#
# A scene file defines:
#   build_scene <- function(txt, ctx) { ...; return(<gganim object>) }
# txt = on-screen strings for the current language (from episode.yaml)
# ctx = list(lang, seconds, fps, col, palette, family, episode_dir, brand)
# The theme, fonts and output size are handled here, so scenes stay short.

suppressPackageStartupMessages({
  library(ggplot2)
  library(gganimate)
  library(jsonlite)
})

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1) stop("usage: render_scene.R job.json")
job <- fromJSON(args[1], simplifyDataFrame = FALSE)

this_file <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])
r_dir <- dirname(normalizePath(this_file))
source(file.path(r_dir, "fonts.R"))
source(file.path(r_dir, "theme_koshish.R"))

brand  <- job$brand
family <- pick_family(job$lang, brand)
theme_set(theme_koshish(brand, family))
update_geom_defaults("text",  list(family = family, colour = brand$colors$fg))
update_geom_defaults("label", list(family = family))

ctx <- list(
  lang = job$lang, seconds = job$seconds, fps = job$fps,
  col = brand$colors, palette = koshish_palette(brand), family = family,
  episode_dir = job$episode_dir, brand = brand
)

scene_env <- new.env(parent = globalenv())
source(job$scene, local = scene_env, chdir = TRUE)
if (!exists("build_scene", envir = scene_env, inherits = FALSE)) {
  stop("Scene ", job$scene, " must define build_scene(txt, ctx)")
}
anim <- scene_env$build_scene(job$txt, ctx)

fps <- job$fps
nframes <- max(ceiling(job$seconds * fps), fps)
video <- animate(   # assigned so Rscript does not auto-print it (printing opens a browser)
  anim,
  nframes  = nframes,
  fps      = fps,
  width    = brand$video$width,
  height   = brand$video$height,
  res      = 150,
  device   = "ragg_png",
  bg       = brand$colors$bg,   # device fill: no white bars around fixed-aspect plots
  end_pause = min(round(fps * 0.6), floor(nframes / 4)),
  renderer = av_renderer(job$out)
)
cat("wrote", job$out, "\n")
