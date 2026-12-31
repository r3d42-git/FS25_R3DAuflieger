-- Test the packaged script without a wheel physics hook or log output.
local park
function addModEventListener(p) park=p end
function print() error('Unexpected diagnostic output') end
dofile(arg[1])
park:update(50)

local function vehicle(id,name,x,z,yaw)
    local v={isServer=true, configFileName='mod/'..name..'.xml', isAddedToPhysics=true,
        components={{node=id}}, spec_wheels={brakePedal=1,wheels={}}, x=x,z=z,yaw=yaw}
    return v
end
local tractor=vehicle(1,'tractor',5,4,179)
local td=vehicle(2,'r3dTD20',0,0,-179)
local sk=vehicle(3,'r3dSK30',0,-3,171)
local vehicles={tractor,td,sk,vehicle(4,'unrelated',0,1,0)}
g_currentMission={vehicleSystem={vehicles=vehicles}}
-- Minimal joint adapter. Assert the native calls and captured frames, not a
-- prediction of tyre/soil response. The two axes for pitch/roll stay untouched.
local joints, markers = {}, 0
local function attach(parent,child,id,limit)
    local frame={vehicle=parent}
    local desc={jointIndex=id,jointTransform=frame,allowsJointLimitMovement=false}
    local impl={object=child,jointDescIndex=3,jointRotLimit={.4,math.rad(limit),.6}}
    local input={node={vehicle=child}}
    local j={desc=desc,impl=impl,limit=math.rad(limit),offset=0,writes=0}
    joints[id]=j
    function parent:getImplementByObject(c) if c==child then return j.impl end end
    function parent:getAttacherJointByJointDescIndex(i) assert(i==3) return desc end
    function child:getActiveInputAttacherJoint() return input end
    return j
end
local front=attach(tractor,td,10,60)
local rear=attach(td,sk,20,65)
function localDirectionToLocal(input,frame,x,y,z)
    assert(x==0 and y==0 and z==1)
    local a=math.rad(input.vehicle.yaw-frame.vehicle.yaw)
    return math.sin(a),0,math.cos(a)
end
function createTransformGroup() markers=markers+1 return {} end
function link(frame,marker) marker.parent=frame end
function setRotation(marker,x,y,z)
    assert(marker.parent and x==0 and z==0)
    marker.offset=y
end
function delete(marker) assert(marker.parent) markers=markers-1 end
function setJointFrame(id,index,frame)
    local j=assert(joints[id])
    assert(index==0 and (frame.parent or frame)==j.desc.jointTransform)
    assert(not j.locked)
    j.offset=frame.offset or 0
    j.writes=j.writes+1
end
function setJointRotationLimit(id,axis,enabled,lo,hi)
    local j=assert(joints[id])
    assert(axis==1 and enabled and lo==-hi)
    if hi==0 then
        local expected=(j.impl.object.yaw-j.desc.jointTransform.vehicle.yaw+180)%360-180
        assert(math.abs(math.deg(j.offset)-expected)<1e-6 and not j.locked)
    else
        assert(j.locked and hi==j.limit)
    end
    j.locked=hi==0
    j.writes=j.writes+1
end
function addImpulse() error('No impulses in parking mode') end
function tractor:getIsMotorStarted() return self.running end
function tractor:getLastSpeed() return self.speed or 0 end
function tractor:getAxisForward() return self.pedal or 0 end
function td:getAttacherVehicle() return self.tractor end
function td:getAttachedImplements() return self.items end
local function ticks(n,dt)
    for i=1,n do park:update(dt or 50) end
end
td.tractor=tractor
td.items={{object=sk}}
tractor.running=true
ticks(8)
assert(front.writes==0 and rear.writes==0)
tractor.running=false
ticks(1)
assert(front.locked and rear.locked and markers==0)
assert(front.writes==2 and rear.writes==2)
td.spec_wheels.brakePedal=0
ticks(4)
assert(not front.locked and not rear.locked)
td.spec_wheels.brakePedal=1
ticks(12000)
assert(front.locked and rear.locked and front.writes==6 and rear.writes==6 and markers==0)
local function free()
    assert(not front.locked and not rear.locked and front.offset==0 and rear.offset==0)
end
-- First frame after restart, even before the next attachment check.
tractor.running=true
ticks(1,1)
free()
ticks(1)
assert(not park.rigs[td])
tractor.running=false
for _,angle in ipairs({-59,-43,-1,0,1,43,59}) do
    tractor.yaw,td.yaw,sk.yaw=0,angle,0
    ticks(1)
    assert(front.locked and rear.locked and markers==0)
    tractor.running=true
    ticks(1)
    free()
    tractor.running=false
end
-- Don't lock incomplete attachment, moving rigs, clients or unknown trailers.
td.isServer=false
ticks(1)
free()
td.isServer=true
rear.impl.attachingIsInProgress=true
ticks(1)
free()
rear.impl.attachingIsInProgress=false
tractor.speed=.7
ticks(1)
free()
tractor.speed=0
tractor.pedal=.1
ticks(1)
free()
tractor.pedal=0
td.items={{object=vehicles[4]}}
ticks(1)
free()
td.items={{object=sk}}
rear.desc.jointIndex=0
ticks(1)
free()
rear.desc.jointIndex=20
ticks(1)
assert(front.locked and rear.locked)
-- A rebuilt joint can have the same object and numeric ID, but new limits.
local old=rear.writes
rear.impl.jointRotLimit={.4,math.rad(65),.6}
rear.locked,rear.offset=false,0
tractor.running=true
ticks(1)
assert(rear.writes==old)
free()
tractor.running=false
ticks(1)
assert(front.locked and rear.locked)
-- Removing the tractor leaves the saddle available for restoration.
front.desc.jointIndex=0
front.locked,front.offset=false,0
td.tractor=nil
ticks(1)
assert(not park.rigs[td])
free()
-- Dolly alone, including fresh load without any wheel contact samples.
td.tractor=tractor
front.desc.jointIndex=10
td.items={}
for _,wheel in ipairs(td.spec_wheels.wheels) do wheel.physics.hasGroundContact=false end
ticks(1)
assert(front.locked and not rear.locked)
td.items={{object=sk}}
ticks(1)
assert(front.locked and rear.locked and markers==0)
park:deleteMap()
free()
assert(next(park.rigs)==nil)
