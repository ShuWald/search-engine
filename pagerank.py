
def pagerank(g: dict[int, list[int]]) -> dict[int, float]:
    P = list(g.keys())
    L = list(g.values())
    N = len(P)
    I = {page: 1/N for page in P}
    R = {}
    converged = False
    lamb = 0.15

    while not converged:
        R = {page: lamb/N for page in P}
        dead_end = 0.0

        for i in range(N):
            page = P[i]
            Q = L[i]
            if Q:
                for q in Q:
                    R[q] += (1 - lamb) * I[page] / len(Q)
            else:
                dead_end += I[page]

        if dead_end > 0:
            dead_end_split = (1 - lamb) * dead_end / N
            for q in P:
                R[q] += dead_end_split
        converged = all(abs(R[page] - I[page]) < 1e-6 for page in P)
        I = R
    return R
