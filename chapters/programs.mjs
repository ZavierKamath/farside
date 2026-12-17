// Example programs in the mock editor. Each entry carries the active line at the four beats.
export default [
  ['radio.py',
   [2,3,4,4], `def tick(camera, radio):
    photo = camera.read()
    if photo:
        radio.send(photo)`,
   [4,6,7,10], `outbox = []

def tick(camera, radio):
    photo = camera.read()
    if photo:
        outbox.append(photo)
    if not radio.connected:
        return
    while outbox:
        radio.send(outbox.pop(0))`],
  ['sample.py',
   [2,3,4,5], `def collect(arm):
    arm.lower()
    arm.wait_for_contact()
    sleep(2)
    arm.lift()`,
   [2,3,5,6], `def collect(arm):
    arm.lower()
    arm.wait_for_contact()
    while arm.grams < 60:
        wait_for_tick()
    arm.lift()`],
  ['drive.py',
   [2,3,4,5], `def drive(rover, scout, beacon):
    path = plan(scout.map, rover.pos, beacon)
    for step in path:
        if not rover.move(step):
            break`,
   [2,4,6,8], `def drive(rover, scout, beacon):
    version = None
    while rover.pos != beacon:
        if version != scout.version:
            version = scout.version
            path = plan(scout.map,
                        rover.pos, beacon)
        rover.move(path.pop(0))`],
  ['camera.py',
   [1,3,1,4], `def run(camera, disk):
    last = 0
    for shot in range(last + 1, 5):
        camera.expose(shot)`,
   [1,5,2,4], `def run(camera, disk):
    last = disk.read("shot", default=0)
    for shot in range(last + 1, 5):
        camera.expose(shot)
        disk.write("shot", shot)`],
  ['wind.py',
   [1,2,2,3], `for hour in range(0, 12, 4):
    balloon.height = HIGH
    drift(hours=4)`,
   [1,2,3,4], `winds = [HIGH, MIDDLE, LOW]
for height in winds:
    balloon.height = height
    drift(hours=4)`],
  ['stack.py',
   [1,2,3,4], `image = blank()
for frame in photos:
    image += frame
save(image / len(photos))`,
   [1,2,3,5], `image = blank()
for i, frame in enumerate(photos):
    aligned = shift(frame, x=-i)
    image += aligned
save(image / len(photos))`],
  ['sails.py',
   [1,2,4,5], `for sail, strip in zip(sails, split(photo, 10)):
    sail.carry(strip)

def receive(strips):
    return join(strips, missing=BLACK)`,
   [1,3,6,7], `parts = encode(photo, total=10, needed=6)
for sail, part in zip(sails, parts):
    sail.carry(part)

def receive(parts):
    if len(parts) >= 6:
        return decode(parts)`]
];
