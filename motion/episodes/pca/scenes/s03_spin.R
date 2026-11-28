# Scene 3: spin a line through the cloud; the spread of the projections grows until it
# lands on the direction of maximum variance (principal component 1)

build_scene <- function(txt, ctx) {
  source(file.path(ctx$episode_dir, "data.R"), local = TRUE)
  pts <- cloud_2d()
  P <- as.matrix(pts[, c("x", "y")])
  ev <- eigen(cov(P))$vectors[, 1]
  best <- atan2(ev[2], ev[1])
  angles <- best + c(-90, -60, -30, 40, 15, 0) * pi / 180
  total <- sum(apply(P, 2, var))
  L <- 4

  frames <- lapply(seq_along(angles), function(k) {
    u <- c(cos(angles[k]), sin(angles[k]))
    s <- as.numeric(P %*% u)
    list(
      proj = data.frame(state = k, id = pts$id, x = pts$x, y = pts$y, px = s * u[1], py = s * u[2]),
      line = data.frame(state = k, x = -L * u[1], y = -L * u[2], xend = L * u[1], yend = L * u[2]),
      lab  = sprintf(txt$spread, 100 * var(s) / total)
    )
  })
  proj <- do.call(rbind, lapply(frames, `[[`, "proj"))
  line <- do.call(rbind, lapply(frames, `[[`, "line"))
  # the state names ARE the labels ("spread captured: 57%"), shown via {closest_state};
  # zero-width spaces keep them unique if two angles round to the same percentage
  lv <- vapply(frames, `[[`, character(1), "lab")
  lv <- paste0(lv, strrep("\u200b", seq_along(lv) - 1))
  proj$state <- factor(lv[proj$state], levels = lv)
  line$state <- factor(lv[line$state], levels = lv)

  ggplot() +
    geom_segment(data = proj, aes(x = x, y = y, xend = px, yend = py, group = id),
                 colour = ctx$col$muted, linewidth = 0.25, alpha = 0.6) +
    geom_point(data = proj, aes(x, y, group = id), colour = ctx$col$fg, size = 2.6, alpha = 0.55) +
    geom_segment(data = line, aes(x = x, y = y, xend = xend, yend = yend, group = 1),
                 colour = ctx$col$accent2, linewidth = 1.6) +
    geom_point(data = proj, aes(px, py, group = id), colour = ctx$col$accent1, size = 2.8) +
    coord_equal(xlim = c(-4, 4), ylim = c(-4, 4)) +
    labs(title = "{closest_state}", x = NULL, y = NULL) +
    theme(axis.text = element_blank()) +
    transition_states(state, transition_length = 2, state_length = 1, wrap = FALSE) +
    ease_aes("cubic-in-out")
}
