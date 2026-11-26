"""Study spatial comparisons (model metres or optical metres, kept separate).

Distances follow the retained analysis definition. Averages use the supplied source
samples; target segments are continuous between consecutive recorded nodes.
"""
import numpy as np
from scipy.spatial.distance import cdist

DIRECTIONS = ('q_to_r', 'r_to_q', 'bidirectional', 'max_directed_mean')


def polyline(points, reference):
    if len(reference) == 1:
        return np.linalg.norm(points-reference[0], axis=1)
    a = reference[:-1]
    v = np.diff(reference, axis=0)
    den = np.einsum('ij,ij->i', v, v)
    t = np.einsum('nsi,si->ns', points[:,None]-a, v)/np.where(den>0, den, 1)
    return np.linalg.norm(points[:,None]-a-np.clip(t,0,1)[:,:,None]*v, axis=2).min(axis=1)


def scalar_projection(points, reference):
    answers = []
    for point in points:
        best = float('inf')
        for a,b in zip(reference[:-1], reference[1:]):
            segment = b-a
            den = float(segment@segment)
            t = max(0.,min(1.,float((point-a)@segment)/den)) if den else 0.
            best = min(best,float(np.linalg.norm(point-(a+t*segment))))
        answers.append(best)
    return np.array(answers)


def geometric(points, reference, method):
    if method == 'points':
        forward = cdist(points,reference).min(1)
        reverse = cdist(reference,points).min(1)
    elif method == 'polyline':
        forward = polyline(points,reference)
        reverse = polyline(reference,points)
    else:
        raise ValueError(f'Unknown spatial method: {method}')
    f,r = float(forward.mean()),float(reverse.mean())
    return dict(zip(DIRECTIONS,[f,r,(f+r)/2,max(f,r)]))


def superiority(departure, prescribed):
    if not departure or not prescribed:
        raise ValueError('Both prescribed and departure queries are required for A')
    d = np.asarray(departure)[:,None]
    p = np.asarray(prescribed)[None,:]
    return float(((d>p)+.5*(d==p)).mean())
