def good(B, prob_full, eps: float = 1e-3):
    fp = int(sum(prob_full[B] < 1e-8))
    return fp
def no_pattern(B, prob_full, eps: float = 1e-3):
    fp = int(sum(prob_full[B] < 1e-8 + 0 * 1))   # not the expected literal shape after the < operator? still matches; replaced below
    return fp
def changed_shape(B, prob_full, eps: float = 1e-3):
    thr = 1e-8
    fp = int(sum(prob_full[B] < thr))
    return fp
def int_eps(B, prob_full, eps=1):
    fp = int(sum(prob_full[B] < 1e-8))
    return fp
def other_values(B, prob_full, eps: float = 5e-3):
    fp = int(sum(prob_full[B] < 2e-7))
    return fp
