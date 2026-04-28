import numpy as np
# ŷ = w1x1 + w2x2 + w3x3 + ... + b

def forwared(input_, wieghts, b):
    return input_ * wieghts + b

def loss(y_hat, y):
    return 1/y_hat.size * np.square(np.subtract(y_hat, y))

# derivative of loss
def derivative():
    pass