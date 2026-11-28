# Scene 5: the same 120 samples move from "two random genes" to "PC1 vs PC2"
# and the three cell types separate, although PCA never saw the labels

build_scene <- function(txt, ctx) {
  source(file.path(ctx$episode_dir, "data.R"), local = TRUE)
  d <- pca_data()
  pc <- prcomp(d$X, center = TRUE, scale. = TRUE)
  types <- unlist(txt$types)
  states <- unlist(txt$states)
  tlab <- factor(types[match(d$type, c("A", "B", "C"))], levels = types)

  df <- rbind(
    data.frame(id = seq_along(tlab), x = z(d$X[, d$quiet[1]]), y = z(d$X[, d$quiet[2]]),
               type = tlab, state = states[1]),
    data.frame(id = seq_along(tlab), x = z(pc$x[, 1]), y = z(pc$x[, 2]),
               type = tlab, state = states[2])
  )
  df$state <- factor(df$state, levels = states)
  # one label per group, placed just above its cluster (not on the points), kept inside
  # the panel, and only visible once the groups have separated
  lim <- c(-3, 3)
  cx <- aggregate(x ~ type + state, data = df, FUN = mean)
  cy <- aggregate(y ~ type + state, data = df, FUN = max)
  cent <- merge(cx, cy, by = c("type", "state"))
  cent$state <- factor(as.character(cent$state), levels = states)
  cent$x <- clamp(cent$x, lim, pad = 0.6)
  cent$y <- clamp(cent$y + 0.35, lim, pad = 0.2)
  cent$a <- ifelse(cent$state == states[2], 1, 0)

  ggplot(df, aes(x, y, colour = type)) +
    geom_point(aes(group = id), size = 4, alpha = 0.9) +
    geom_text(data = cent, aes(label = type, group = type, alpha = a), size = 6.5, fontface = "bold",
              vjust = 0, show.legend = FALSE) +
    scale_colour_manual(values = ctx$palette) +
    scale_alpha_identity() +
    coord_equal(xlim = lim, ylim = lim) +
    labs(title = "{closest_state}", x = NULL, y = NULL) +
    theme(axis.text = element_blank(), legend.position = "none") +
    transition_states(state, transition_length = 3, state_length = 2, wrap = FALSE) +
    ease_aes("cubic-in-out")
}
