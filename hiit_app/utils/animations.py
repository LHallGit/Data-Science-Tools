"""
Stick-figure exercise animations rendered on an HTML5 canvas.

Each animation is a self-contained HTML/JS snippet injected via
st.components.v1.html().  Poses are 22-float lists (normalised 0-1):
  [head_x, head_y, shoulder_x, shoulder_y, hip_x, hip_y,
   l_elbow_x, l_elbow_y, l_wrist_x, l_wrist_y,
   r_elbow_x, r_elbow_y, r_wrist_x, r_wrist_y,
   l_knee_x, l_knee_y, l_foot_x, l_foot_y,
   r_knee_x, r_knee_y, r_foot_x, r_foot_y]
All x/y are multiplied by the canvas width/height at render time.
"""
import hashlib
import json

# ── Neutral standing pose ─────────────────────────────────────────────────────
_N = [.50,.09, .50,.24, .50,.50, .36,.40, .33,.52, .64,.40, .67,.52,
      .44,.69, .42,.90, .56,.69, .58,.90]

# ── Movement-pattern keyframes ────────────────────────────────────────────────
# Each pattern is a list of 2-3 poses; the animation ping-pongs through them.
_KEYFRAMES = {
    # ── Squat ─────────────────────────────────────────────────────────────────
    "squat": [
        _N,
        [.50,.31, .50,.46, .50,.72, .38,.62, .36,.72, .62,.62, .64,.72,
         .24,.82, .26,.92, .76,.82, .74,.92],
    ],
    # ── Push-up (front-view wide arms) ────────────────────────────────────────
    "push": [
        [.50,.09, .50,.24, .50,.50, .20,.35, .10,.52, .80,.35, .90,.52,
         .44,.69, .42,.90, .56,.69, .58,.90],
        [.50,.15, .50,.30, .50,.56, .22,.43, .14,.59, .78,.43, .86,.59,
         .44,.73, .42,.90, .56,.73, .58,.90],
    ],
    # ── Lunge (forward) ───────────────────────────────────────────────────────
    "lunge": [
        _N,
        [.50,.14, .50,.30, .50,.58, .38,.43, .36,.57, .62,.43, .64,.57,
         .36,.72, .28,.90, .62,.78, .65,.92],
    ],
    # ── Jump ──────────────────────────────────────────────────────────────────
    "jump": [
        _N,
        [.50,.04, .50,.18, .50,.44, .28,.10, .24,.02, .72,.10, .76,.02,
         .38,.62, .34,.80, .62,.62, .66,.80],
    ],
    # ── Plank (subtle breathing movement) ────────────────────────────────────
    "plank": [
        [.50,.16, .50,.30, .50,.54, .22,.34, .12,.50, .78,.34, .88,.50,
         .43,.71, .41,.90, .57,.71, .59,.90],
        [.50,.17, .50,.31, .50,.55, .22,.35, .12,.51, .78,.35, .88,.51,
         .43,.72, .41,.90, .57,.72, .59,.90],
    ],
    # ── Mountain Climber (alternating knee drives) ────────────────────────────
    "mountain_climber": [
        [.50,.16, .50,.30, .50,.54, .22,.34, .12,.50, .78,.34, .88,.50,
         .36,.62, .38,.82, .57,.71, .59,.90],
        [.50,.16, .50,.30, .50,.54, .22,.34, .12,.50, .78,.34, .88,.50,
         .43,.71, .41,.90, .46,.62, .50,.80],
    ],
    # ── Crunch (hands behind head, fold forward) ──────────────────────────────
    "crunch": [
        [.50,.09, .50,.24, .50,.50, .28,.22, .36,.14, .72,.22, .64,.14,
         .44,.69, .42,.90, .56,.69, .58,.90],
        [.50,.28, .50,.42, .50,.62, .30,.40, .38,.46, .70,.40, .62,.46,
         .44,.69, .42,.90, .56,.69, .58,.90],
    ],
    # ── Bent-over row ─────────────────────────────────────────────────────────
    "row": [
        [.50,.30, .48,.42, .52,.58, .34,.54, .30,.68, .66,.50, .70,.64,
         .46,.74, .42,.92, .54,.74, .58,.92],
        [.50,.30, .48,.42, .52,.58, .44,.46, .50,.42, .66,.50, .70,.64,
         .46,.74, .42,.92, .54,.74, .58,.92],
    ],
    # ── Overhead press ────────────────────────────────────────────────────────
    "press_overhead": [
        [.50,.09, .50,.24, .50,.50, .32,.28, .30,.17, .68,.28, .70,.17,
         .44,.69, .42,.90, .56,.69, .58,.90],
        [.50,.09, .50,.24, .50,.50, .36,.12, .38,.02, .64,.12, .62,.02,
         .44,.69, .42,.90, .56,.69, .58,.90],
    ],
    # ── Hip-hinge swing (KB swing / sledgehammer) ─────────────────────────────
    "swing": [
        [.50,.32, .50,.44, .50,.62, .44,.60, .40,.74, .56,.60, .60,.74,
         .44,.76, .40,.92, .56,.76, .60,.92],
        [.50,.09, .50,.24, .50,.50, .36,.32, .32,.22, .64,.32, .68,.22,
         .44,.69, .42,.90, .56,.69, .58,.90],
    ],
    # ── Hip hinge / deadlift ─────────────────────────────────────────────────
    "hinge": [
        _N,
        [.50,.34, .46,.46, .52,.60, .38,.56, .34,.70, .66,.56, .68,.70,
         .44,.76, .42,.92, .56,.76, .58,.92],
    ],
    # ── Bicep curl ────────────────────────────────────────────────────────────
    "curl": [
        _N,
        [.50,.09, .50,.24, .50,.50, .36,.40, .36,.28, .64,.40, .64,.28,
         .44,.69, .42,.90, .56,.69, .58,.90],
    ],
    # ── Tricep dip ────────────────────────────────────────────────────────────
    "dip": [
        [.50,.09, .50,.24, .50,.50, .24,.34, .16,.50, .76,.34, .84,.50,
         .44,.69, .42,.90, .56,.69, .58,.90],
        [.50,.14, .50,.29, .50,.55, .26,.38, .20,.50, .74,.38, .80,.50,
         .44,.73, .42,.90, .56,.73, .58,.90],
    ],
    # ── High knees / running (alternating strides) ────────────────────────────
    "run": [
        [.50,.09, .50,.24, .50,.50, .38,.32, .42,.22, .68,.44, .72,.54,
         .42,.54, .40,.70, .62,.74, .68,.94],
        [.50,.09, .50,.24, .50,.50, .32,.44, .28,.54, .62,.32, .58,.22,
         .38,.74, .32,.94, .58,.54, .60,.70],
    ],
    # ── Burpee (3-phase: stand → plank → jump) ────────────────────────────────
    "burpee": [
        _N,
        [.50,.16, .50,.30, .50,.54, .22,.34, .12,.50, .78,.34, .88,.50,
         .43,.71, .41,.90, .57,.71, .59,.90],
        [.50,.04, .50,.18, .50,.44, .28,.10, .24,.02, .72,.10, .76,.02,
         .38,.62, .34,.80, .62,.62, .66,.80],
    ],
    # ── Ball / object slam ────────────────────────────────────────────────────
    "slam": [
        [.50,.06, .50,.20, .50,.44, .32,.08, .34,.01, .68,.08, .66,.01,
         .42,.62, .40,.82, .58,.62, .60,.82],
        [.50,.29, .50,.43, .50,.62, .38,.52, .40,.64, .62,.52, .60,.64,
         .42,.78, .40,.94, .58,.78, .60,.94],
    ],
    # ── Torso rotation (Russian twist / woodchop) ─────────────────────────────
    "rotation": [
        [.50,.09, .50,.24, .50,.50, .34,.38, .22,.43, .54,.38, .42,.43,
         .44,.69, .42,.90, .56,.69, .58,.90],
        [.50,.09, .50,.24, .50,.50, .46,.38, .58,.43, .66,.38, .78,.43,
         .44,.69, .42,.90, .56,.69, .58,.90],
    ],
    # ── Glute bridge / hip thrust ─────────────────────────────────────────────
    "hip_thrust": [
        [.50,.42, .50,.56, .50,.72, .36,.62, .34,.74, .64,.62, .66,.74,
         .40,.82, .36,.92, .60,.82, .64,.92],
        [.50,.34, .50,.48, .50,.58, .36,.54, .34,.66, .64,.54, .66,.66,
         .32,.72, .28,.90, .68,.72, .72,.90],
    ],
    # ── Ab-wheel rollout ──────────────────────────────────────────────────────
    "roll": [
        [.50,.22, .50,.38, .50,.62, .36,.48, .34,.60, .64,.48, .66,.60,
         .44,.78, .44,.92, .56,.78, .56,.92],
        [.50,.30, .46,.42, .52,.62, .28,.36, .20,.28, .70,.42, .78,.32,
         .44,.78, .44,.92, .56,.78, .56,.92],
    ],
    # ── Pull-up ───────────────────────────────────────────────────────────────
    "pull_up": [
        [.50,.17, .50,.30, .50,.52, .36,.18, .38,.08, .64,.18, .62,.08,
         .44,.70, .42,.88, .56,.70, .58,.88],
        [.50,.08, .50,.20, .50,.42, .34,.16, .38,.08, .66,.16, .62,.08,
         .44,.60, .42,.78, .56,.60, .58,.78],
    ],
    # ── Loaded carry / farmer walk ────────────────────────────────────────────
    "carry": [
        [.50,.09, .50,.24, .50,.50, .34,.38, .30,.50, .66,.42, .70,.55,
         .40,.65, .34,.82, .60,.73, .66,.94],
        [.50,.09, .50,.24, .50,.50, .34,.42, .30,.55, .66,.38, .70,.50,
         .44,.73, .40,.94, .56,.65, .62,.82],
    ],
}

# ── Animation speed per pattern (ms for one full ping-pong cycle) ─────────────
_SPEEDS = {
    "squat": 1500, "push": 1200, "lunge": 1600, "jump": 900,
    "plank": 2500, "mountain_climber": 700, "crunch": 1800, "row": 1400,
    "press_overhead": 1400, "swing": 1000, "hinge": 1500, "curl": 1400,
    "dip": 1300, "run": 650, "burpee": 2800, "slam": 1100,
    "rotation": 1000, "hip_thrust": 1800, "roll": 2000,
    "pull_up": 1800, "carry": 1200,
}

# ── Exercise-to-pattern mapping ───────────────────────────────────────────────
_PATTERN: dict[str, str] = {
    # bodyweight – cardio / full body
    "Burpees":                      "burpee",
    "Mountain Climbers":            "mountain_climber",
    "Jumping Jacks":                "jump",
    "High Knees":                   "run",
    "Tuck Jumps":                   "jump",
    "Skater Jumps":                 "lunge",
    "Bear Crawl":                   "plank",
    "Plank Jacks":                  "plank",
    # bodyweight – legs
    "Jump Squats":                  "squat",
    "Squats":                       "squat",
    "Reverse Lunges":               "lunge",
    "Lateral Lunges":               "lunge",
    "Glute Bridges":                "hip_thrust",
    "Step-ups":                     "lunge",
    "Wall Sit":                     "squat",
    "Box Jumps":                    "jump",
    # bodyweight – upper body
    "Push-ups":                     "push",
    "Wide Push-ups":                "push",
    "Diamond Push-ups":             "push",
    "Pike Push-ups":                "press_overhead",
    "Tricep Dips":                  "dip",
    "Inchworms":                    "hinge",
    # bodyweight – core
    "Plank":                        "plank",
    "Side Plank":                   "plank",
    "Crunches":                     "crunch",
    "Bicycle Crunches":             "crunch",
    "Leg Raises":                   "crunch",
    "Russian Twists":               "rotation",
    "Superman Hold":                "hinge",
    "Spiderman Plank":              "mountain_climber",
    # dumbbell
    "Dumbbell Thrusters":           "press_overhead",
    "Dumbbell Rows":                "row",
    "Dumbbell Shoulder Press":      "press_overhead",
    "Dumbbell Romanian Deadlifts":  "hinge",
    "Dumbbell Goblet Squats":       "squat",
    "Dumbbell Lunges":              "lunge",
    "Dumbbell Renegade Rows":       "push",
    "Dumbbell Lateral Raises":      "press_overhead",
    "Dumbbell Bicep Curls":         "curl",
    "Dumbbell Chest Press":         "push",
    "Dumbbell Woodchoppers":        "rotation",
    "Dumbbell Sumo Deadlifts":      "squat",
    # kettlebell
    "Kettlebell Swings":            "swing",
    "Kettlebell Goblet Squats":     "squat",
    "Kettlebell Clean and Press":   "press_overhead",
    "Kettlebell Snatches":          "swing",
    # sledgehammer
    "Sledgehammer Tyre Strikes":        "slam",
    "Sledgehammer Overhead Strikes":    "slam",
    "Sledgehammer Rotational Strikes":  "rotation",
    "Sledgehammer Carry and Strike":    "carry",
    # barbell
    "Barbell Deadlifts":            "hinge",
    "Barbell Squats":               "squat",
    "Barbell Romanian Deadlifts":   "hinge",
    "Barbell Clean and Press":      "press_overhead",
    "Barbell Bent Over Rows":       "row",
    "Barbell Thrusters":            "press_overhead",
    # power twister
    "Power Twister Chest Press":    "push",
    "Power Twister Curl":           "curl",
    "Power Twister Lateral Press":  "press_overhead",
    "Power Twister Overhead Press": "press_overhead",
    # ab wheel
    "Kneeling Ab Rollouts":         "roll",
    "Ab Wheel Rollouts":            "roll",
    "Ab Wheel Pike":                "plank",
    # medium tyre
    "Medium Tyre Flips":            "hinge",
    "Tyre Jump-ins":                "jump",
    "Tyre Push":                    "plank",
    "Tyre Lateral Hops":            "jump",
    # large tyre
    "Large Tyre Flips":             "hinge",
    "Large Tyre Box Jumps":         "jump",
    "Large Tyre Push Sled":         "plank",
    # deadball
    "Deadball Slams":               "slam",
    "Deadball Over-the-Shoulder":   "slam",
    "Deadball Squat and Carry":     "carry",
    "Deadball Russian Twists":      "rotation",
    "Deadball Burpees":             "burpee",
    # wall ball
    "Wall Ball Shots":              "slam",
    "Wall Ball Side Throws":        "rotation",
    "Wall Ball Overhead Slams":     "slam",
    "Wall Ball Squat Throws":       "slam",
}

# ── HTML/JS template (placeholders: __UID__ __KF__ __W__ __H__ __SPEED__ __LABEL__) ──
_HTML = """\
<div style="display:flex;flex-direction:column;align-items:center;gap:3px;">
<canvas id="anim___UID__" width="__W__" height="__H__"
  style="border-radius:10px;background:linear-gradient(180deg,#1a1a2e 0%,#0e1117 100%);display:block;">
</canvas>
<div style="color:#888;font-size:11px;text-align:center;max-width:__W__px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">__LABEL__</div>
</div>
<script>
(function(){
var c=document.getElementById('anim___UID__');
if(!c)return;
var x=c.getContext('2d'),W=c.width,H=c.height;
var KF=__KF__,SP=__SPEED__;
var t0=null,alive=true;
function lp(a,b,t){return a+(b-a)*t;}
function ez(t){return .5-.5*Math.cos(t*Math.PI);}
function ps(t){
  var n=KF.length-1;
  if(!n)return KF[0];
  var cy=t%1,pp=cy<.5?cy*2:2-cy*2,po=pp*n;
  var i=Math.min(Math.floor(po),n-1),f=ez(po-i);
  return KF[i].map(function(v,j){return lp(v,KF[Math.min(i+1,n)][j],f);});
}
function sg(x1,y1,x2,y2){x.beginPath();x.moveTo(x1,y1);x.lineTo(x2,y2);x.stroke();}
function dr(p){
  x.clearRect(0,0,W,H);
  var hw=p[0]*W,hy=p[1]*H,sw=p[2]*W,sy=p[3]*H,pw=p[4]*W,py=p[5]*H,
      lEw=p[6]*W,lEy=p[7]*H,lWw=p[8]*W,lWy=p[9]*H,
      rEw=p[10]*W,rEy=p[11]*H,rWw=p[12]*W,rWy=p[13]*H,
      lKw=p[14]*W,lKy=p[15]*H,lFw=p[16]*W,lFy=p[17]*H,
      rKw=p[18]*W,rKy=p[19]*H,rFw=p[20]*W,rFy=p[21]*H;
  x.strokeStyle='#e74c3c';x.fillStyle='#e74c3c';
  x.lineWidth=Math.max(2,W*.018);x.lineCap='round';x.lineJoin='round';
  sg(sw,sy,pw,py);
  sg(sw,sy,lEw,lEy);sg(lEw,lEy,lWw,lWy);
  sg(sw,sy,rEw,rEy);sg(rEw,rEy,rWw,rWy);
  sg(pw,py,lKw,lKy);sg(lKw,lKy,lFw,lFy);
  sg(pw,py,rKw,rKy);sg(rKw,rKy,rFw,rFy);
  x.beginPath();x.arc(hw,hy,Math.max(7,H*.065),0,Math.PI*2);x.fill();
}
function fr(ts){
  if(!alive)return;
  if(!t0)t0=ts;
  dr(ps((ts-t0)/SP));
  requestAnimationFrame(fr);
}
new MutationObserver(function(m,o){
  if(!document.contains(c)){alive=false;o.disconnect();}
}).observe(document.body,{childList:true,subtree:true});
requestAnimationFrame(fr);
})();
</script>"""


def get_animation_html(
    exercise_name: str,
    width: int = 160,
    height: int = 190,
    show_label: bool = True,
) -> str:
    """Return a self-contained HTML+JS snippet that animates the given exercise."""
    pattern = _PATTERN.get(exercise_name, "squat")
    kf = _KEYFRAMES.get(pattern, _KEYFRAMES["squat"])
    speed = _SPEEDS.get(pattern, 1500)
    # Deterministic UID so identical exercises don't cause iframe reload on re-renders
    uid = hashlib.md5(exercise_name.encode()).hexdigest()[:8]
    label = exercise_name if show_label else ""
    return (
        _HTML
        .replace("__UID__", uid)
        .replace("__KF__", json.dumps(kf))
        .replace("__W__", str(width))
        .replace("__H__", str(height))
        .replace("__SPEED__", str(speed))
        .replace("__LABEL__", label)
    )
