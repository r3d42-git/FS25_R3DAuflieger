-- SK 30 only. Extra lateral tire support while the stationary body lowers.
R3DSideHold = {}

local SIDES = {[2]="left", [3]="right"}
local AXLE_Y, AXLE_Z = .75, -2.36  -- apply at chassis COM height, between axles
local PIN_Y, PIN_Z = 1.212, 3.25

function R3DSideHold.prerequisitesPresent(specializations)
    return SpecializationUtil.hasSpecialization(Trailer, specializations)
        and SpecializationUtil.hasSpecialization(Wheels, specializations)
end

function R3DSideHold.registerEventListeners(vehicleType)
    for _, name in ipairs({"onStopTipping", "onUpdateTick", "onEndTipping", "onStartTipping"}) do
        SpecializationUtil.registerEventListener(vehicleType, name, R3DSideHold)
    end
end

local function driving(root, limit)
    return math.abs(root:getLastSpeed()) > limit
        or (root.getAxisForward and math.abs(root:getAxisForward()) > .05)
        or (root.getCruiseControlAxis and root:getCruiseControlAxis() ~= 0)
end

local function contact(self, index)
    local wheel = self:getWheelFromWheelIndex(index)
    return wheel and wheel.physics and wheel.physics.hasGroundContact
end

-- Use the initial horizontal cross-track axis even for an angled rig.
local function sample(s)
    local x, y, z = localToWorld(s.node, 0, AXLE_Y, AXLE_Z)
    local px, _, pz = localToWorld(s.node, 0, PIN_Y, PIN_Z)
    local dx, dz = x - s.x, z - s.z
    s.axle = dx*s.nx + dz*s.nz
    s.pin = (px - s.px)*s.nx + (pz - s.pz)*s.nz
    s.maxAxle = math.max(s.maxAxle, math.abs(s.axle))
    s.maxPin = math.max(s.maxPin, math.abs(s.pin))
    return x, y, z, dx*s.nz - dz*s.nx
end

local function finish(self, reason)
    local s = self.r3dSideHold
    if not s then return end
    self.r3dSideHold = nil
    print(string.format("[R3D SK30] %s %s %.2fs pin=%.1fcm peak=%.1fcm tandem=%.1fcm peak=%.1fcm impulses=%d",
        s.side, reason, s.ms*.001, s.pin*100, s.maxPin*100, s.axle*100, s.maxAxle*100, s.count))
end

-- Trailer raises this event at the start of closing, before the first downstroke.
function R3DSideHold:onStopTipping()
    if not self.isServer then return end
    finish(self, "restart")
    local side = SIDES[self.spec_trailer.currentTipSideIndex]
    if not side or not self.isAddedToPhysics or not self:getAttacherVehicle() then return end
    local root = self:getRootVehicle()
    if driving(root, .15) then
        print("[R3D SK30] " .. side .. " skipped: driving")
        return
    end
    local node = self.components[1].node
    local fx, _, fz = localDirectionToWorld(node, 0, 0, 1)
    local length = math.sqrt(fx*fx + fz*fz)
    if length < .9 then return end
    local x, _, z = localToWorld(node, 0, AXLE_Y, AXLE_Z)
    local px, _, pz = localToWorld(node, 0, PIN_Y, PIN_Z)
    self.r3dSideHold = {node=node, root=root, side=side, nx=fz/length, nz=-fx/length,
        x=x, z=z, px=px, pz=pz, axle=0, pin=0, maxAxle=0, maxPin=0, count=0, ms=0}
end

function R3DSideHold:onUpdateTick(dt)
    local s = self.r3dSideHold
    if not s or dt <= 0 then return end
    if not self.isAddedToPhysics or not self:getAttacherVehicle() or self:getRootVehicle() ~= s.root
        or self:getTipState() ~= Trailer.TIPSTATE_CLOSING or SIDES[self.spec_trailer.currentTipSideIndex] ~= s.side then
        return finish(self, "interrupted")
    end
    s.ms = s.ms + dt
    local x, y, z, forward = sample(s)
    if driving(s.root, .4) or math.abs(forward) > .08 then return finish(self, "driving") end
    if s.ms > 14000 or math.abs(s.axle) > .3 or math.abs(s.pin) > .3 then return finish(self, "limit") end
    if not ((contact(self, 1) or contact(self, 3)) and (contact(self, 2) or contact(self, 4))) then
        return finish(self, "contact")
    end

    -- Damped lateral correction. No joint changes, pose or velocity overrides.
    local vx, _, vz = getVelocityAtWorldPos(s.node, x, y, z)
    local slip = vx*s.nx + vz*s.nz
    if math.abs(slip) > .5 then return finish(self, "impact") end
    if math.abs(s.axle) < .001 and math.abs(slip) < .003 then return end
    local accel = math.max(-1.2, math.min(1.2, -55*s.axle - 12*slip))
    local impulse = getMass(s.node) * accel * math.min(dt, 40) * .001
    addImpulse(s.node, impulse*s.nx, 0, impulse*s.nz, x, y, z, false)
    s.count = s.count + 1
end

function R3DSideHold:onStartTipping()
    finish(self, "reopened")
end

function R3DSideHold:onEndTipping()
    if self.r3dSideHold and self.isAddedToPhysics then sample(self.r3dSideHold) end
    finish(self, "closed")
end
