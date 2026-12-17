"""Print the observatory cutouts at 2x. Needs rsvg-convert, Pillow, numpy, scipy."""

from io import BytesIO
from pathlib import Path
from random import Random
from subprocess import check_output

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

out = Path(__file__).parent
rng = np.random.default_rng(402)
r = Random(802)
svg = []
ink, blue, plum, rust, sun, gold = "090818", "252440", "49314a", "c55432", "fff0bd", "ffa65b"


def paint(c):
    if not c:
        return "none"
    return "#" + c if len(c) == 6 and all(ch in "0123456789abcdef" for ch in c) else f"url(#{c})"


def grad(name, colors, x=0, y=1):
    stops = "".join(f'<stop offset="{k}%" stop-color="#{v}"/>' for k, v in colors)
    svg.append(f'<linearGradient id="{name}" x2="{x}" y2="{y}">{stops}</linearGradient>')


def path(d, c, stroke=None, width=1, a=1):
    svg.append(f'<path d="M{d}" fill="{paint(c)}" stroke="{paint(stroke)}" '
               f'stroke-width="{width}" opacity="{a}"/>')


def line(d, c, w=1, a=1):
    path(d, None, c, w, a)


def rect(x, y, w, h, c, a=1, radius=0):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
               f'fill="{paint(c)}" opacity="{a}"/>')


def disc(x, y, rad, c, stroke=None, w=1, ry=None):
    svg.append(f'<ellipse cx="{x}" cy="{y}" rx="{rad}" ry="{ry or rad}" '
               f'fill="{paint(c)}" stroke="{paint(stroke)}" stroke-width="{w}"/>')


def begin(transform):
    svg.append(f'<g transform="{transform}">')


def end():
    svg.append("</g>")


def print_layer(name, x, y, width, height, haze=()):
    # Fine paper tooth, flecks of missing ink and light leaking through the emulsion.
    W, H = width * 2, height * 2
    src = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*2}" height="{H*2}" '
           f'viewBox="{x} {y} {width} {height}">' + "".join(svg) + "</svg>")
    svg.clear()
    png = check_output(["rsvg-convert"], input=src.encode())
    layer = Image.open(BytesIO(png)).convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    p = np.asarray(layer, dtype="f").copy()
    rgb = p[:, :, :3]
    fine = rng.standard_normal((H, W), dtype="f")
    grain = fine * 5 + gaussian_filter(fine, 1.4) * 12 + gaussian_filter(fine, (2, 9)) * 29
    rgb += grain[..., None] * (0.68 + rgb / 180)
    rgb += (np.maximum(0, fine - 2.02) ** 2 * 43)[..., None]
    if haze:
        yy, xx = np.ogrid[:H, :W]
        for u, v, w, h, color, alpha in haze:
            fog = alpha * np.exp(-((xx/2+x-u)/w)**2 - ((yy/2+y-v)/h)**2)
            fog *= np.clip((yy / 2) / 70, 0, 1)
            f = Image.new("RGBA", (W, H), "#" + color)
            f.putalpha(Image.fromarray((255 * fog).astype("uint8")))
            layer = Image.alpha_composite(f, Image.fromarray(p.clip(0, 255).astype("uint8")))
            p = np.asarray(layer, dtype="f").copy()
    Image.fromarray(p.clip(0, 255).astype("uint8")).save(out / f"dome-{name}.webp", quality=95, method=6)


def head():
    grad("skin", [(0, "1a1020"), (49, "321526"), (78, "783131"), (95, "df6338"), (100, "ffad60")], 1, .08)
    # The cheek and short upturned nose are outlined by the bright side of the glass.
    path("393 834 Q405 818 398 807 L382 769 Q387 710 455 722 Q486 729 483 756 L484 766 "
         "Q482 773 485 776 L493 783 Q495 786 488 788 L486 789 Q485 795 482 796 L483 799 "
         "Q482 802 479 803 C479 818 475 822 457 821 Q447 821 446 844 L394 846Z", "skin")
    path("409 793 Q425 812 464 817 L478 814 Q475 822 457 821 L449 840 L412 831Z", "381626")
    path("451 821 L462 821 L449 827 L446 841 L440 844Z", rust)
    path("470 750 L483 753 484 767 482 771 483 763 480 756Z M483 771 Q483 777 493 783 L494 785 "
         "488 787 489 784 483 781 479 775Z M486 789 L484 795 480 796 483 793Z M479 803 Q478 821 469 820 L476 814Z", "ffbf70")
    line("484 774 Q485 778 493 783 L494 785 M478 810 Q477 819 470 820", sun, 1.25)
    path("483 796 Q478 798 473 796 Q477 801 483 799Z", "67242a")
    line("482 799 L478 800", "ff9456", 1.5)
    path("463 782 L478 775 481 780 471 789 457 790Z", "b94532")
    for i in range(10):
        disc(r.uniform(462, 478), r.uniform(782, 790), r.uniform(.25, 1.1), "88302d")
    path("459 766 Q462 758 476 759 L478 762 Q470 760 459 766", "371321")
    # Clusters of dark locks, cut into the embers on the rim.
    hair = ("398 817 Q385 814 373 799 L374 808 Q364 801 361 789 L360 797 Q351 790 352 778 "
            "Q341 775 337 762 Q343 767 347 764 Q338 753 344 736 L337 741 Q337 730 353 717 "
            "Q346 717 341 721 Q344 710 363 707 Q358 703 347 705 Q358 698 375 702 "
            "Q367 693 369 684 Q376 696 389 694 Q399 681 422 681 Q412 684 411 688 "
            "C439 677 450 699 468 694 Q463 700 454 700 Q468 706 484 700 Q481 710 474 711 "
            "Q485 711 492 721 L484 719 Q495 729 484 747 Q485 737 480 732 "
            "Q480 746 462 753 Q467 748 464 743 Q462 755 447 763 Q453 752 449 748 "
            "Q443 763 435 768 L434 781 428 780 Q424 764 413 769 Q400 773 411 790 Q415 796 420 796 "
            "Q419 805 412 811 L413 807 Q405 816 398 817Z")
    path(hair, "0c0917", "df5930", 1.1)
    path("352 778 Q341 763 348 738 L342 737 Q347 727 361 719 L350 718 Q359 711 376 710 "
         "L369 705 389 705 Q402 690 427 693 L448 703 Q429 700 420 708 Q397 706 388 720 "
         "L395 718 Q363 735 364 767 L361 758Z", "271325")
    path("344 740 L338 741 Q340 731 355 718 L347 718 Q353 711 369 709 L358 704 380 706 "
         "Q371 697 370 688 Q378 699 394 696 Q402 685 414 683 L404 692 Q423 684 439 691 "
         "Q415 686 393 706 L398 697 Q390 707 369 713 L378 712 Q355 719 344 740Z", "a5402d")
    path("342 752 Q347 732 366 728 Q350 738 350 750 L346 745 345 759Z M349 766 Q351 773 363 783 "
         "L356 780 358 789Z M458 701 Q479 714 484 700 L477 712 474 710 482 718Z M472 736 "
         "Q474 747 462 753 L467 745Z", "823032")
    line("341 735 Q344 728 357 719 L349 719 Q354 711 368 710 M355 704 Q365 702 377 704 "
         "M371 689 Q377 699 389 696 Q399 685 416 682 M411 689 Q425 683 437 690 M346 747 "
         "Q340 757 352 767 M439 691 Q456 698 465 695", gold, 1.6)
    line("345 710 Q360 698 374 711 M367 699 Q351 687 337 706 M387 698 Q377 674 355 689 "
         "M415 687 Q433 678 447 692 M472 712 Q487 705 496 723 M344 744 Q335 754 343 761", rust, .97)
    line("342 731 Q347 724 354 719 M351 714 L359 711 M377 694 L382 696 M404 684 L415 682", sun, 1.5)
    for i in range(66):
        x, y = r.uniform(351, 422), r.uniform(711, 752)
        line(f"{x} {y} q4 -9 16 -14", r.choice(["ee8954", "30182b", "ad4930"]), r.uniform(.4, 1.4), r.uniform(.07, .26))
    path("432 783 C427 756 403 763 406 780 C407 791 418 805 427 795 Q431 792 427 787Z", "733035")
    path("427 783 Q421 765 413 775 C411 782 420 787 418 791 L424 790 Q419 786 421 781Z", "381325")
    line("411 789 Q401 769 415 767 Q425 765 429 777 M419 796 Q424 800 428 794", "dc5d37", 1.4)
    print_layer("head", 330, 670, 175, 185)


def coat():
    grad("coat", [(0, "693040"), (16, "2b2039"), (45, "121125"), (81, "0b0a1b"), (100, "60303c")], 1, .3)
    grad("scarf", [(0, "f77536"), (14, "af3625"), (28, "672233"), (62, "341324"), (93, "a53425"), (100, "ff8740")], 1, 0)
    path("282 983 L296 923 Q304 902 324 888 Q339 850 381 832 L446 839 Q489 858 505 967Z", "coat")
    path("294 939 L304 908 325 883 333 875 320 907 331 896 313 948Z M331 877 L344 856 371 839 345 872Z", "59233a")
    path("290 951 L295 922 303 902 321 886 333 863 366 839 345 863 327 889 310 904Z", rust)
    line("293 934 L301 908 324 886 334 862 364 842", gold, 1.6)
    line("308 965 Q324 903 332 892 L367 865 M319 938 L326 921 M317 925 L325 910", "815064", .8)
    # The folded hood bunches behind the neck.
    path("350 878 Q341 887 324 879 L314 876 321 856 Q309 846 320 841 Q327 831 344 827 L362 821 "
         "Q364 811 379 807 L394 812 414 839 409 858Z", "231a30")
    path("319 855 Q312 837 359 826 L370 816 388 810 369 833 338 840 326 845Z M315 873 Q353 844 382 856 L334 863Z", "643144")
    path("321 856 L316 846 321 839 355 825 364 816 378 808 391 811 373 813 361 826 326 842Z "
         "M314 875 L320 857 329 849 322 866 331 861Z", rust)
    line("315 874 L321 857 316 847 322 840 347 828 M359 823 L367 813 379 808", gold, 1.7)
    path("348 871 Q320 869 324 878 L353 877 386 855Z M329 852 L378 832 347 849Z", "151225")
    path("366 830 Q367 808 385 804 Q401 817 429 822 L454 824 Q464 837 458 848 L468 857 "
         "L456 879 Q449 868 424 865 L384 852Z", "scarf")
    path("376 812 Q396 831 447 827 L455 824 Q447 834 422 831 L394 826Z M385 835 "
         "Q416 851 454 841 L461 839 454 848 434 854Z M455 858 L464 857 458 868Z", "e4562b")
    path("369 818 Q399 849 440 838 L411 837 386 829Z M397 848 L456 857 434 859Z", "49142a")
    line("369 825 Q370 810 385 805 M376 815 Q388 828 412 831 M452 825 L458 830 M457 845 L466 857 460 870", gold, 1.5)
    path("471 878 L480 883 489 931 467 904Z", "61304a")
    line("468 865 L481 884 493 943", "f37841", 1.7)
    print_layer("coat", 272, 798, 245, 180)


def arm():
    grad("sleeve", [(0, "733141"), (17, "342039"), (38, "201a32"), (68, "0e0d21"), (100, "070815")])
    grad("finger", [(0, "ffab5d"), (11, "db663e"), (38, "a33b2c"), (100, "3a192b")])
    path("341 978 C345 877 375 843 407 850 Q437 850 452 892 L477 915 Q507 900 526 907 L551 894 "
         "L564 944 510 980Z", "sleeve")
    path("352 934 Q368 849 406 850 Q421 849 436 866 Q397 847 379 872 L383 867Z "
         "M447 885 L479 916 499 904 480 928 457 916 463 912Z M510 907 L536 901 529 923 524 911 490 924Z", "5a2c42")
    path("394 851 Q413 844 430 858 L440 865 456 892 478 913 L498 905 516 906 531 901 529 909 526 907 "
         "488 917 477 918 452 894 425 860Z", "ad4736")
    line("412 851 Q437 854 453 892 L478 914 500 906 519 907 534 900", "ff9456", 1.8)
    line("363 927 C380 829 420 843 442 889 L461 912 M440 915 L461 929 444 923 M458 937 L470 942 503 918 M373 946 L365 963", "87465a", .8)
    path("439 883 L454 905 441 900 478 936 458 926 450 927 464 954 433 932Z M494 941 L524 917 515 942Z", "0d0c20")
    # A worn embroidered moon patch on his left sleeve.
    begin("translate(400 901) rotate(-16) scale(.94 1)")
    disc(0, 0, 22, "291a2c", "803e43", 1.5)
    disc(0, 0, 19, "151328", "ca663d", 1.3)
    disc(0, 0, 11, "9f4438")
    path("-9 -6 Q-2 -15 7 -9 L3 -8 6 -5 -2 -7 -1 -4 -8 -2Z M3 10 L8 5 10 5 8 8Z", "f79b58")
    line("-12 -1 Q-22 10 -3 6 Q20 2 13 -4 L9 -4", "ffcc70", 1.8)
    path("11 -15 L12 -11 15 -10 12 -9 11 -6 10 -9 7 -10 10 -11Z", sun)
    for i in range(38):
        begin(f"rotate({i*360/38})")
        line("0 18 L0 21", "ffae64", .6, .55)
        end()
    end()
    # His fingers lie over the focus wheel. The thumb is on the near face.
    path("537 900 L560 884 574 879 582 881 592 880 Q598 880 607 892 L608 898 604 901 601 898 "
         "Q600 908 595 904 L590 898 583 899 572 906 Q586 901 589 907 Q591 912 583 914 "
         "L570 920 548 922Z", "finger")
    path("556 913 L572 892 582 887 591 890 599 902 596 902 591 893 586 894 565 915Z "
         "M596 886 L605 897 598 893Z", "682332")
    line("543 897 L561 884 574 879 582 881 592 880 Q598 880 607 892 M577 882 L589 884 601 898 "
         "M568 909 Q590 898 589 910", "ffd381", 1.6)
    path("520 901 L540 890 564 922 539 944Z", "301d33")
    path("520 901 L541 889 545 895 525 907Z M542 897 L562 919 556 923Z", "ac4737")
    line("517 904 L541 889 562 916", gold, 1.7)
    for i in range(7):
        line(f"{526+i*3} {906+i*5} l16 -10", "0f0e1e", 1.4)
    print_layer("arm", 335, 840, 285, 140)


def glass():
    # Raking reflections taper out before they reach the sky.
    for x, y, w, a in [(198, 677, 56, .07), (215, 710, 8, .09), (673, 733, 61, .05),
                       (703, 744, 5, .07), (1150, 671, 33, .05), (1174, 682, 7, .06)]:
        path(f"{x} {y} l{-196+w} 236 h{-w}Z", "ffcf94", a=a)
    for i in range(340):
        x, y = r.uniform(0, 1200), r.uniform(699, 917)
        l = r.expovariate(.23)
        line(f"{x} {y} l{-.8*l} {l}", r.choice(["ffc07c", "acacc7"]), r.uniform(.3, 1.2), r.uniform(.02, .26))
    # Heavy laminated edge, rubber gasket, and recessed bolts.
    path("-10 788 Q550 1013 1210 800 L1210 970 -10 970Z", ink)
    line("-10 780 Q550 1005 1210 792", "ea8c62", 1.3, .7)
    line("-10 788 Q550 1013 1210 800", "f69b61", 2.4)
    line("-10 792 Q550 1017 1210 804", "843649", 4)
    line("-10 802 Q550 1027 1210 814", plum, 2)
    line("-10 825 Q550 1050 1210 837", "27213a", 25)
    line("-10 815 Q550 1040 1210 827", "835064", 2)
    line("-10 838 Q550 1063 1210 850", "3e3049", 3)
    for x, y, a in [(49, 810, 19), (213, 859, 13), (1034, 851, -14), (1163, 814, -18)]:
        begin(f"translate({x} {y}) rotate({a})")
        rect(-19, -5, 39, 60, "0a0918", radius=5)
        line("-19 2 L-15 -5 18 -5 21 0", "d76c4b", 2)
        for j in [6, 40]:
            disc(1, j, 5, ink, "513145", 2)
            line(f"-3 {j} l3 -4 4 1", "c77758", 1.2)
        end()
    for i in range(10):
        x = i * 14 + 82
        rect(x, 851 + (x-82)*.29, 7, 4, "0c0a1d")
    # Desk / shaded reading lamps and cable trough.
    path("-5 873 L115 887 157 917 208 921 266 948 294 948 302 970 -5 970Z", ink)
    path("0 873 L115 887 157 917 208 921 266 948 108 932Z", "38223a")
    line("0 873 L115 887 157 917 208 921 266 948 294 948", "c46243", 1.8)
    for i in range(5):
        x, y = 12+i*17, 894+i*2.5
        path(f"{x} {y} l10 1 10 6 -11 -1Z", [gold, rust, ink, ink, "e88a57"][i])
    for x, y, h in [(98, 904, 17), (148, 930, 13), (192, 934, 13)]:
        rect(x, y-h, 23, h, ink)
        disc(x+11.5, y-h, 11.5, plum, ry=3.5)
        line(f"{x} {y} v{-h} l5 -3 13 1", "c76a4d", 1.5)
        for j in range(4):
            line(f"{x+2+j*3} {y-3} v{-h+5}", plum, 1)
    path("467 944 L512 913 570 907 678 913 736 958 1075 958 1121 907 1210 873 1210 972 467 970Z", ink)
    line("507 915 L570 907 678 913 736 958 M1075 958 L1121 907 1210 873", "794058", 3)
    line("628 911 L678 913 706 935 M1092 938 L1121 907 1210 873", gold, 1.3)
    for i in range(3):
        line(f"{1111+i*22} {940-i*9} l15 -6", [rust, "b1a1b4", ink][i], 5)
    print_layer("glass", 0, 645, 1200, 315, [
        (478, 836, 292, 90, "fd7937", .32), (905, 794, 265, 90, "f1987b", .18),
        (27, 801, 199, 40, "ef6a39", .25), (1068, 845, 102, 48, "e86531", .23),
    ])


def tube():
    # Illumination from the left grazes the long axis of each machined cylinder.
    grad("enamel", [(0, "ffe19a"), (3, "b04e34"), (7, "6c3241"), (15, "46283c"),
                    (22, "2e213b"), (40, "181329"), (44, "0c0b1d"), (92, "090919"), (100, "312342")])
    grad("metal", [(0, "fff8c5"), (6, "ffbd65"), (12, "a7503b"), (21, "e28857"), (24, "ffb95e"),
                   (27, "975048"), (49, "56293b"), (53, "3a2130"), (62, "160e21"), (91, "33182b"), (100, "ad5944")])
    grad("lens", [(0, "ffb369"), (14, "8d4650"), (39, "372549"), (64, "161023"), (95, "090819")], .67, .6)
    # Focal reducer, grooved focus ring and detector housing.
    rect(-179, -14, 70, 28, "metal")
    rect(-174, -18, 31, 36, "enamel", radius=3)
    rect(-171, -20, 7, 40, ink)
    rect(-171, -20, 1, 40, "metal")
    rect(-162, -11, 14, 2, "e5814a")
    for i in range(6):
        rect(-141 + 3*i, -17, 2, 34, "enamel")
    rect(-122, -25, 35, 50, "enamel", radius=4)
    rect(-116, -25, 3, 50, "metal")
    path("-101 -29 L-74 -40 56 -40 56 40 -74 40 -101 29Z", "enamel")
    line("-102 -28 L-74 -40 56 -40", gold, 1.8)
    rect(-76, -40, 134, 80, "enamel")
    rect(-74, -29, 125, 2, "fa995d", .56)
    rect(-73, -26, 125, 1, gold, .26)
    rect(-73, 30, 125, 2, "623749")
    rect(-78, -39, 137, 3, "f18a53", .7)
    # Punched slots in the mirror cell.
    for i in range(10):
        rect(-68+4*i, -18, 2, 11, ink, radius=.9)
        rect(-68+4*i, -18, .7, 10, "935165")
    for i in range(125):
        line(f"{r.uniform(-75, 45)} {r.uniform(-35, 27)} l{r.uniform(.5, 14)} 0",
             r.choice([ink, "ffd28d", "d87552"]), r.uniform(.3, 1.1), r.uniform(.05, .36))
    # Narrower inner tube visible between the braces.
    rect(51, -25, 109, 50, "enamel")
    rect(51, -23, 109, 8, ink, .64)
    for x in range(68, 146, 7):
        rect(x, -26, 2, 52, "enamel")
    for s in [-1, 1]:
        begin(f"scale(1 {s})")
        for y, w in [(31, 3), (39, 5)]:
            rect(54, y-1, 114, w, "metal")
        end()
    for x, s in [(60, 1), (106, -1)]:
        line(f"{x} {-s*37} l44 {s*74}", ink, 9)
        line(f"{x-2} {-s*37} l44 {s*74}", plum, 2)
        line(f"{x+2} {-s*37} l44 {s*74}", "b96548", 1.6)
    rect(147, -45, 63, 90, "enamel")
    rect(148, -32, 53, 2, "e97a47")
    rect(148, -20, 53, 4, "723241", .75)
    rect(148, -21, 53, 1.3, "f6ad64")
    for x, w, h in [(-84, 11, 42), (-31, 8, 45), (42, 5, 44), (53, 13, 46),
                    (144, 11, 48), (159, 4, 46), (190, 5, 47), (199, 13, 51)]:
        rect(x, -h, w, h*2, ink, radius=1.5)
        rect(x, -h, 2.6, h*2, "metal")
        rect(x+3, -h, w-3, h*2, "enamel" if x != 144 else "metal")
        rect(x+w-1, -h, 1, h*2, "713846")
        rect(x, -h, w-1, 1.8, "ffcf77")
        if w > 6:
            for y in [-31, -11, 12, 31]:
                disc(x+w/2, y, 1.7, ink)
                disc(x+w/2-.4, y-.4, .85, "efa967" if y < 0 else "634259")
    for x in range(168, 189, 4):
        rect(x, -11, 2, 21, ink, radius=1)
    disc(211, 0, 12, ink, "metal", 3, 49.5)
    disc(212, 0, 9, "lens", "56354b", 1.8, 43)
    path("207 -18 Q211 -58 217 -33 L218 -17 206 9Z", "db7871", a=.38)
    line("218 -34 Q226 -8 219 25", "ffa76c", 1.1)
    line("205 -11 Q206 -40 211 -40", sun, 1.5)
    # Parallel finder, rails, and safety leash.
    for x in [-37, 23]:
        path(f"{x} -41 l2 -14 10 0 5 14Z", ink)
        line(f"{x} -41 l2 -14", rust, 2)
        rect(x-3, -44, 23, 5, "metal")
    rect(-69, -69, 133, 15, "enamel")
    rect(-82, -66, 18, 10, "metal")
    rect(-87, -69, 10, 15, "enamel")
    rect(60, -73, 27, 23, "enamel", radius=2)
    for x in [-68, -37, 23, 60, 77, 84]:
        rect(x, -72, 4, 21, "metal")
    rect(-11, -76, 7, 8, ink)
    rect(-14, -78, 13, 4, "metal")
    rect(-62, -65, 122, 1.3, "af675d")
    line("-81 -56 Q-99 -54 -103 -21", "20152b", 3.5)
    line("-81 -57 Q-101 -55 -104 -21", rust, 1.1)
    rect(-59, 39, 184, 9, ink)
    rect(-59, 45, 184, 2, "6f3d4e")
    rect(72, 42, 45, 10, "enamel")
    for x in [-66, 72, 121]:
        rect(x, 35, 9, 12, "metal")
    print_layer("tube", -185, -82, 415, 150)


def mount():
    grad("support", [(0, "d36540"), (8, "492740"), (31, "271a33"), (60, "0e0b1e"), (100, "080818")], 1, 0)
    path("-78 129 L-57 92 -45 7 45 7 58 86 97 122Z", "support")
    line("-72 129 L-56 89 -43 12", gold, 3)
    path("-41 97 L-34 62 20 50 35 96Z", ink)
    for i in range(6):
        rect(-25, 64+i*5, 49, 2, "32233f")
    for s in (1, -1):
        begin(f"scale({s} 1)")
        line("32 49 L40 84 53 94", "824051", 3)
        end()
    rect(-78, 93, 164, 16, ink, radius=3)
    rect(-73, 94, 151, 2, "8e4c54")
    rect(-73, 94, 37, 2, "ffb664")
    print_layer("mount", -90, 0, 195, 130)


def wheel():
    grad("bevel", [(0, "ffdd85"), (15, "e27642"), (34, "754253"), (60, "301d33"), (100, "090818")], .45, 1)
    disc(0, 0, 51, ink, "bevel", 4)
    disc(0, 0, 46, "bevel")
    disc(0, 0, 41, ink)
    disc(0, 0, 34, "1d162c", "8a4651", 1.5)
    for i in range(72):
        begin(f"rotate({i*5})")
        rect(-.66, -50, 1.32, 6 if i%3==0 else 2, "e79865" if i%3==0 else "794253")
        end()
    for i in range(6):
        begin(f"rotate({i*60})")
        path("-4 -14 L-9 -29 Q0 -34 9 -29 L4 -14Z", ink)
        line("-8 -28 L-4 -15 4 -15", "693949", 1.3)
        disc(0, -38, 2.8, "ad614e")
        disc(0, -37, 1.9, ink)
        end()
    disc(0, 0, 14, ink, "bevel", 2)
    disc(0, 0, 10, "bevel")
    disc(0, 0, 6, "150f24")
    line("-2 -5 L-5 0 -2 5", "df8152", 1.7)
    path("-3 -49 L3 -49 0 -39Z", sun)
    print_layer("wheel", -55, -55, 110, 110)


if __name__ == "__main__":
    head()
    coat()
    arm()
    glass()
    tube()
    mount()
    wheel()
