//@ B=SampleRail PX=SR_
// Worked example for sc_build.py: a short side rail with pipes that end in glands, a framed panel, a flat-following rail and one screw seat.
const core = band(40, 100, [[12.0, 13.5, 0, 4], [12.0, 13.5, 36, 40]]);
frame(66, 90, 3.5, 24, 12.2, 13.0, 13.6, 1);
[46, 54].forEach(d => { pipe([C(12.75, d, 3), C(12.75, d, 14), C(12.75, d + 5, 20), C(12.75, d + 5, 37)], .9, 3); hexA(C(12.75, d, 3.5), C(12.75, d, 6), 1.25); hexA(C(12.75, d + 5, 34), C(12.75, d + 5, 36.5), 1.25); });
arcrod(51, 78, [[12.75, 30, .9]]); // both ends finish inside a pipe
cz(12.75, 78, 23.3, 37, 1.3);
Drail(2, 12.75, 11.5, 1.3);
fuse(core);
//---
seat("s1", 94, 38, 13.5);
bolts([[70, 2, 13.5, .3, 1.8, 0], [86, 2, 13.5, .3, 1.8, 0]]);
brass(B);
"example built"
