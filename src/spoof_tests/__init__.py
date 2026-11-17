"""
spoof_tests - The fakes (attacks) for the Ammolite spoof-testing project

Each file here is one trick that someone could use to fake a gem.
Every trick works the same way:
    - it takes a photo (and a strength from 0 to 1)
    - it gives back a faked copy of the photo
    - the original photo is never changed

    colour.py        change the colours
    geometry.py      rotate or crop the photo
    blur_noise.py    make the photo blurry or grainy
    compression.py   save the photo at low quality (blocky patches)
    screen.py        make it look like a photo of a phone screen
    splice.py        cut part of one gem and paste it onto another
    fake_pattern.py  draw a brand-new fake gem with the same colours

src/run_attacks.py runs all of them and checks if they fool the matcher.
"""
