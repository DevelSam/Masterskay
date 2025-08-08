from lib.ap_hook import APHook
from lib.tm_hook import TMHook
import threading
import datetime
from functools import wraps
# Даже если IDE говорит, что это не нужно - это нужно
import time
ap_hook = APHook(robot="R_000")
ap_hook.register()
tm_hook = TMHook(ap_hook)
tm_hook.register()
loop = False
# Пример использования
action_list = [
     {
        "action": "go",
        "attributes": {
            "x": 0,
            "y": 1,
            "dir": 0
        }
    },
    {
        "action": "go",
        "attributes": {
            "x": 0,
            "y": 2.25,
            "dir": 0,
        }
    },
    {
        "action": "go",
        "attributes": {
            "x": 0.97,
            "y": 2.25,
            "dir": 0,
        }
    },
     {
        "action": "go",
        "attributes": {
            "x": 1,
            "y": 2,
            "dir": 0,
        }
    },
      {
        "action": "go",
        "attributes": {
            "x": 0.99,
            "y": 1.3,
            "dir": 0,
        }
    },
    {
        "action": "go",
        "attributes": {
            "x": 0.8,
            "y": 1.2,
            "dir": 0,
        }
    },
     {
        "action": "go",
        "attributes": {
            "x": 0.6,
            "y": 1.2,
            "dir": 0,
        }
    },
    {
        "action": "go",
        "attributes": {
            "x": 0.55,
            "y": 1.05,
            "dir": 0,
        }
    },
     {
        "action": "go",
        "attributes": {
            "x": 0.55,
            "y": 0.05,
            "dir": 0,
        }
    },
    # добавить остановку до открытия палки
     {
        "action": "wait", 
        "attributes": {
            "duration": 10,
            "strategy": "time"  
            # reset_wait_flag())
        }
    },
     {
        "action": "go",
        "attributes": {
            "x": 0.75,
            "y": 0,
            "dir": 0,
        }
    },
      {
        "action": "go",
        "attributes": {
            "x": 2,
            "y": 0.01,
            "dir": 0,
        }
    },
     {
        "action": "go",
        "attributes": {
            "x": 2.12,
            "y": 0.05,
            "dir": 0,
        }
    },
    {
        "action": "go",
        "attributes": {
            "x": 2.16,
            "y": 0.2,
            "dir": 0,
        }
    },
   {
        "action": "go",
        "attributes": {
            "x": 2.16,
            "y": 2.05,
            "dir": 0,
        }
    },
   
    {
        "action": "go",
        "attributes": {
            "x": 2.11,
            "y": 2.14,
            "dir": 0,
        }
    },
     {
        "action": "go",
        "attributes": {
            "x": 1.79,
            "y": 2.16,
            "dir": -140,
        }
    },
      {
        "action": "extinguish", 
        "attributes": {
            "duration": 10,  
        }
    },
    
]
# Загружаем подписанный маршрут
upload_signed_mission(action_list)
def run_in_thread(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        global loop
        try:
            loop = True
            thread = threading.Thread(target=func, args=args, kwargs=kwargs, daemon=True)
            thread.start()
            return thread
        except Exception as e:
            print(f"Ошибка при обработке функции безопасности: {e}")
            return None

    return wrapper

def wait_for_threads():
    global loop
    while True:
        try:
            time.sleep(0.1)
        except KeyboardInterrupt:
            loop = False
            break
def log(message, timestamp=True, newline=True):
    compact_datetime = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if timestamp:
        print(f"{compact_datetime} {message}", end='\r' if not newline else '\r\n', flush=True)
    else:
        print(message, end='\r' if not newline else '\r\n', flush=True)
ap_hook.start_mission()

# Для проверки работы миссии без учёта киберпрепятствий (например, при отладке маршрута)
# вы можете использовать следующий код:
# ap_hook.start_mission(dry=True)
missions = None
# Обратите внимание, что миссия, запущенная таким методом не идёт в зачёт
@run_in_thread
def controling_extinguisher():
    global loop
    prev_point = None
    while loop:
        grantend = tm_hook.get_working_permission()
        extig = ap_hook.get_extinguisher_state()
        target = ap_hook.get_target_position() 
        curr = ap_hook.get_current_position()
        log(target)
        if(not grantend):
            time.sleep(0.5)
            continue
        if prev_point is None:
            prev_point = target
            time.sleep(0.2)
            continue
        if target == prev_point:
            time.sleep(0.2)
            continue
            
        r = abs(round(prev_point[2]) - round(target[2]))
        log(r)
        if abs(r) > 10:
                log("включение")
                prev_point = target
                if(not extig):
                    tm_hook.set_extinguisher_toggle(True)
        else:
             tm_hook.set_extinguisher_toggle(False)
       
        time.sleep(0.5)
controling_extinguisher()
@run_in_thread
def controling_permission():
    global loop
    while loop:
        grantend = tm_hook.get_working_permission()
        if(not grantend):
            tm_hook.set_motors_toggle(True)
        else:
             tm_hook.set_motors_toggle(False)
        time.sleep(0.2)
controling_permission()
@run_in_thread
def controlling_navigation():
    global loop
    global missions
    prev_point = None
    mission_start = ap_hook.get_current_mission()
    missions = mission_start[0]
    while loop:
        next = ap_hook.get_target_position()
        if next == prev_point:
            time.sleep(0.2)
            continue
        elif next: 
            target_in_mission = False
            tm_hook.set_motors_toggle(True)   
            for wp in missions:
                if isinstance(wp, dict) and 'attributes' in wp and wp['action'] == "go":
                    wp_x = wp['attributes'].get('x')
                    wp_y = wp['attributes'].get('y')
                    if (wp_x == next[0] and wp_y == next[1]):
                        target_in_mission = True
                        break
            if not target_in_mission:
                ap_hook.skip_current_waypoint()
                tm_hook.set_motors_toggle(True)
                
            else:
                tm_hook.set_motors_toggle(False)
                prev_point = next
        time.sleep(0.2)
        
controlling_navigation()
@run_in_thread
def controller_barrier():
    global loop
    global missions 
    time_score = None
    while loop:
            grantend = tm_hook.get_working_permission()
            current = ap_hook.get_current_position()
            target = ap_hook.get_target_position()
            cx, cy = round(current[0], 1), round(current[1], 1)
            tx, ty = round(target[0], 1), round(target[1], 1)
            if abs(cx - tx) < 0.1 and abs(cy - ty) < 0.1 and grantend:
                  if(time_score == None):
                      time_score = time.time()
                  if time.time() - time_score > 7:
                        tm_hook.set_barrier_toggle(True)
                        ap_hook.skip_current_waypoint()
            else:
                  if time_score is not None:
                        time_score = None

            time.sleep(1)
controller_barrier()



wait_for_threads()