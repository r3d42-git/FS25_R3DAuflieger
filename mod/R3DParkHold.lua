-- TD 20: keep the current hitch and saddle angles while parked.
local park = {now=0, nextCheck=0, rigs={}}

local function ready(vehicle)
    return vehicle and vehicle.isServer and vehicle.isAddedToPhysics and vehicle.components
        and vehicle.components[1] and vehicle.components[1].node
end

-- Only touch the two live attacher joints. The index is reused after detach,
-- so an index alone never identifies the joint to restore.
local function current(j)
    return ready(j.parent) and ready(j.child)
        and j.parent:getImplementByObject(j.child)==j.implement
        and j.implement.jointRotLimit==j.limits and not j.implement.isDetaching
        and j.parent:getAttacherJointByJointDescIndex(j.implement.jointDescIndex)==j.desc
        and j.desc.jointIndex==j.id and j.desc.jointTransform==j.frame
end

local function prepare(parent,child)
    if not (parent.getImplementByObject and parent.getAttacherJointByJointDescIndex
        and child.getActiveInputAttacherJoint) then return nil end
    local implement=parent:getImplementByObject(child)
    if not implement or implement.isDetaching or implement.attachingIsInProgress
        or not implement.jointDescIndex then return nil end
    local desc=parent:getAttacherJointByJointDescIndex(implement.jointDescIndex)
    local input=child:getActiveInputAttacherJoint()
    local limit=implement.jointRotLimit and implement.jointRotLimit[2]
    if not desc or not desc.jointIndex or desc.jointIndex<=0 or desc.jointFrameInvalid
        or not desc.jointTransform or not input or not input.node or not limit or limit<=0
        or (desc.allowsLowering and desc.allowsJointLimitMovement)
        or desc.lockDownRotLimit or desc.lockUpRotLimit then return nil end
    -- Same local Y angle as GIANTS AttacherJoints uses during attachment.
    local x,_,z=localDirectionToLocal(input.node,desc.jointTransform,0,0,1)
    if x*x+z*z<.5 then return nil end
    local yaw=(math.atan2 or math.atan)(x,z)
    if math.abs(yaw)>limit+math.rad(2) then return nil end
    return {parent=parent,child=child,implement=implement,desc=desc,id=desc.jointIndex,
            frame=desc.jointTransform,limits=implement.jointRotLimit,limit=limit,yaw=yaw}
end

local function lock(j)
    -- Frame 0 is copied by the physics engine. Give it the current yaw at
    -- the original pivot without rotating the visible drawbar or the vehicle.
    local marker=createTransformGroup('r3dParkFrame')
    link(j.frame,marker)
    setRotation(marker,0,j.yaw,0)
    setJointFrame(j.id,0,marker)
    delete(marker)
    setJointRotationLimit(j.id,1,true,0,0)
end

local function release(s)
    if not s.locks then return end
    for _,j in ipairs(s.locks) do
        if current(j) then
            local limit=j.implement.jointRotLimit[2] or j.limit
            setJointRotationLimit(j.id,1,true,-limit,limit)
            setJointFrame(j.id,0,j.frame)
        end
    end
    s.locks=nil
end

local function driving(root,td)
    return root:getIsMotorStarted() or math.abs(root:getLastSpeed())>.35
        or (root.getAxisForward and math.abs(root:getAxisForward())>.05)
        or (root.spec_wheels.brakePedal or 0)<.9 or (td.spec_wheels.brakePedal or 0)<.9
end

local function parkHold(s,td)
    if s.locks then return end
    if not (setJointFrame and setJointRotationLimit and localDirectionToLocal
        and createTransformGroup and link and setRotation and delete) then return end
    if driving(s.tractor,td) then return end
    local front=prepare(s.tractor,td)
    if not front then return end
    local rear=s.trailer and prepare(td,s.trailer)
    if s.trailer and not rear then return end
    s.locks={front,rear}
    for _,j in ipairs(s.locks) do lock(j) end
end

local function parkTrain(td, tractor, trailer)
    local s=park.rigs[td]
    if not s or s.tractor~=tractor or s.trailer~=trailer then
        if s then release(s) end
        s={tractor=tractor,trailer=trailer}
    end
    parkHold(s,td)
    return s
end

function park:update(dt)
    -- Release every frame, independently of the 50 ms attachment check.
    for td,s in pairs(self.rigs) do
        if s.locks then
            for _,j in ipairs(s.locks) do
                if not current(j) or j.implement.attachingIsInProgress or j.desc.jointFrameInvalid then
                    release(s)
                    break
                end
            end
            if s.locks and driving(s.tractor,td) then release(s) end
        end
    end
    self.now=self.now+dt
    if self.now<self.nextCheck then return end
    self.nextCheck=self.now+50
    local system=g_currentMission and g_currentMission.vehicleSystem
    if not system or not system.vehicles then return end
    local parked={}
    for _,v in ipairs(system.vehicles) do
        if v.configFileName and v.configFileName:match('/r3dTD20%.xml$') and ready(v)
            and v.getAttacherVehicle and v.getAttachedImplements then
            local tractor=v:getAttacherVehicle()
            if ready(tractor) and tractor.getIsMotorStarted and tractor.spec_wheels then
                local sk,other
                for _,item in ipairs(v:getAttachedImplements() or {}) do
                    local a=item.object
                    if ready(a) and a.configFileName and a.configFileName:match('/r3dSK30%.xml$') then
                        sk=a
                    else
                        other=true
                    end
                end
                if not other and not tractor:getIsMotorStarted() then
                    parked[v]=parkTrain(v,tractor,sk)
                end
            end
        end
    end
    for td,s in pairs(self.rigs) do
        if not parked[td] then release(s) end
    end
    self.rigs=parked
end

function park:deleteMap()
    for _,s in pairs(self.rigs) do release(s) end
    self.now,self.nextCheck,self.rigs=0,0,{}
end

addModEventListener(park)
