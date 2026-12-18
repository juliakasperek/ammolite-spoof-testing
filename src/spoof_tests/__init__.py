"""
spoof_tests - Ways of changing a photo, for the Ammolite spoof-testing project

Each file here is one way of changing a gem photo.
Every change works the same way:
    - it takes a photo (and a strength from 0 to 1)
    - it gives back a changed copy of the photo
    - the original photo is never changed

The changes fall into three groups (see GROUPS in src/run_attacks.py):

    Normal changes (the real gem, photographed differently - should be ACCEPTED):
    colour.py        change the colours
    geometry.py      rotate or crop the photo
    blur_noise.py    make the photo blurry or grainy

    Different gem (not the real gem - should be REJECTED):
    fake_pattern.py  draw a brand-new fake gem with the same colours

    Spoofing (a copy of the real gem's photo - should be REJECTED):
    compression.py   save the photo at low quality (blocky patches)
    screen.py        make it look like a photo of a phone screen
    splice.py        cut part of one gem and paste it onto another
    print_copy.py    a high-quality printout, and tilting it in front of the camera

src/run_attacks.py runs all of them (except print_copy.py) and checks if the scanner
gives the right answer. src/run_two_angle.py tests print_copy.py, because a printout
can only be caught with two photos taken at two angles.
"""
