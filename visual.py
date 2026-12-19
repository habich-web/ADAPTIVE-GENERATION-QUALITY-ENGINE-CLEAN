"""Dependency-free RGB image metrics; not an aesthetic classifier."""
from collections import Counter
from math import log2

def analyze_rgb(width, height, pixels):
    if type(width) is not int or type(height) is not int or not (0 < width*height <= 4000000 and width>0 and height>0):
        raise ValueError('invalid dimensions')
    if len(pixels) != width*height:
        raise ValueError('pixel count mismatch')
    lum=[]; colors=Counter()
    for p in pixels:
        if len(p)!=3 or any(type(c) is not int or not 0<=c<=255 for c in p):
            raise ValueError('invalid RGB pixel')
        r,g,b=p; lum.append((.2126*r+.7152*g+.0722*b)/255)
        colors[(r//32,g//32,b//32)]+=1
    n=len(lum); ordered=sorted(lum)
    contrast=ordered[int(.95*(n-1))]-ordered[int(.05*(n-1))]
    entropy=-sum((v/n)*log2(v/n) for v in colors.values())/9
    dark=sum(v<.08 for v in lum)/n; bright=sum(v>.95 for v in lum)/n
    edges=[]
    for i,v in enumerate(lum):
        if i%width: edges.append(abs(v-lum[i-1]))
        if i>=width: edges.append(abs(v-lum[i-width]))
    edge=sum(edges)/max(1,len(edges))
    warnings=[]
    if dark>.8: warnings.append('mostly_dark')
    if bright>.8: warnings.append('mostly_bright')
    if contrast<.12: warnings.append('low_contrast')
    if entropy<.08: warnings.append('limited_palette')
    return dict(mean_luminance=sum(lum)/n, contrast=contrast, palette_entropy=entropy, dark_fraction=dark, bright_fraction=bright, edge_strength=edge, warnings=warnings)
