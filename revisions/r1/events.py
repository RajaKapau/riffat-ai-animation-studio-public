"""White event plate. Composite behind the subject in display space."""
import cv2
import numpy as np


def project(x, aim, pitch, height, resolution):
    """PMX coordinates, vertical ortho span, pitch measured above the horizon."""
    w, h = resolution
    if height <= 0 or w <= 0 or h <= 0:
        raise ValueError('invalid framing')
    v = np.asarray(x)-aim
    return np.stack([w/2+v[..., 0]*h/height,
                     h/2-(v[..., 1]*np.cos(pitch)+v[..., 2]*np.sin(pitch))*h/height], -1)


def plate(frame, track, cues, seed=2027):
    """Return RGB. Track is the prop centre on the 1080 by 1920 output plane."""
    opening, bite, reaction, jump, end = cues
    if not opening < bite < reaction < jump < end or frame not in range(len(track)):
        raise ValueError('invalid timeline')
    image = np.full((1920, 1080, 3), 255, np.uint8)
    gold, marine, coral, sky = (213, 145, 49), (41, 83, 138), (221, 94, 79), (77, 172, 198)

    def pt(x):
        return tuple(np.rint(x).astype(int))

    def tint(c, a):
        return tuple(int(255-(255-v)*min(1., max(0., a))) for v in c)

    def star(x, y, size, color):
        outline = np.array([(0, -1), (.16, -.21), (.66, 0), (.16, .21),
                            (0, 1), (-.16, .21), (-.66, 0), (-.16, -.21)])
        cv2.fillPoly(image, [np.rint([x, y]+size*outline).astype('i')], color, cv2.LINE_AA)

    def spray(origin, start, span, radius, color, count):
        age = (frame-start)/span
        if age < 0 or age >= 1:
            return
        rng = np.random.default_rng(seed+start)
        for i in range(count):
            angle = i*np.pi*2/count + rng.uniform(-.055, .055)
            direction = np.array([np.cos(angle), np.sin(angle)])
            dist = radius*rng.uniform(.68, 1.16)
            p = origin + direction*dist*(1-(1-age)**3) + [0, age**2*radius*.45]
            alpha = (1-age**2)*min(1., age*16)
            c = tint(gold if i % 3 == 0 else color, alpha)
            if i % 4 == 0:
                star(*p, 14*alpha, c)
            else:
                cv2.line(image, pt(p-direction*dist*.24*(1-age)), pt(p), c, 3, cv2.LINE_AA)
                cv2.circle(image, pt(p+direction*10), 3, c, -1, cv2.LINE_AA)

    for start, x, y, color in [(opening, 203, 591, gold), (opening+6, 890, 425, sky),
                                (bite-2, 398, 715, gold), (bite, 778, 650, coral),
                                (reaction, 251, 500, gold), (reaction+3, 910, 566, sky)]:
        t = (frame-start)/19
        if 0 < t < 1:
            fade = np.sin(t*np.pi)
            star(x, y-87*t, 39*fade, tint(color, fade))
            star(x+43, y+32-82*t, 14*fade, tint(marine, fade))
    spray([280, 684], bite, 17, 105, gold, 11)
    spray([893, 486], reaction, 21, 139, sky, 13)
    if jump <= frame < end+9:
        for k in range(1, 11):
            j = frame-k
            if jump <= j < end:
                x, y = track[j]
                # Upper arc remains visible when the lower trail passes behind the torso.
                a = (1-k/11)*min(1., (end+9-frame)/9)
                star(x, y-100-390*np.sin(np.pi*(j-jump)/(end-jump)),
                     15*a, tint(gold, a))
    spray([183, 352], end-1, 36, 223, marine, 32)
    spray([891, 270], end+4, 33, 209, coral, 28)
    spray([121, 1368], end+10, 31, 182, sky, 22)
    if frame >= end:
        rng = np.random.default_rng(seed)
        for i in range(92):
            x, y = rng.uniform(0, 1080), rng.uniform(-470, 410)
            vx, vy, phase = rng.uniform(-2, 2), rng.uniform(4, 15), rng.uniform(0, 6.28)
            age = frame-end
            point = np.array([x+vx*age+18*np.sin(phase+.15*age), y+vy*age+.3*age**2])
            color = tint([gold, sky, marine, coral][i % 4], min(1., (age+1)/6)*.88)
            box = cv2.boxPoints((tuple(point), (5+5*abs(np.sin(phase+.24*age)), 19),
                                 phase*60+8*age))
            cv2.fillConvexPoly(image, box.astype('i'), color, cv2.LINE_AA)
    return image
