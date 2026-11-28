# Simulated expression data shared by the PCA scenes (no downloads, fully reproducible).
# 120 samples from 3 cell types; 60 genes driven by 2 hidden factors plus noise.

pca_data <- function(n_per = 40, n_genes = 60, seed = 7) {
  set.seed(seed)
  type <- rep(c("A", "B", "C"), each = n_per)
  centers <- rbind(A = c(-2.2, 0.3), B = c(2.0, 1.2), C = c(0.2, -2.3))
  z <- centers[type, ] + matrix(rnorm(2 * length(type), sd = 0.6), ncol = 2)
  W <- matrix(rnorm(n_genes * 2), ncol = 2)
  X <- z %*% t(W) + matrix(rnorm(length(type) * n_genes, sd = 1.4), ncol = n_genes)
  colnames(X) <- sprintf("g%02d", seq_len(n_genes))
  signal <- sqrt(rowSums(W^2))
  list(X = X, type = type,
       quiet = order(signal)[1:2],     # two genes with almost no cell-type signal
       loud  = order(-signal)[1:2])
}

# A simple elongated 2-D cloud for the "spin a line" and "rotate" scenes
cloud_2d <- function(n = 110, seed = 3) {
  set.seed(seed)
  x <- rnorm(n, sd = 1.5)
  y <- 0.65 * x + rnorm(n, sd = 0.55)
  data.frame(id = seq_len(n), x = x - mean(x), y = y - mean(y))
}

# z-score helper
z <- function(v) as.numeric(scale(v))
