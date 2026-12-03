(() => {
  "use strict";
  const lab=document.querySelector("#state-lab"); if(!lab)return;
  const $=id=>lab.querySelector("#"+id);
  const phases=["Ready","ModelRunning","ToolsPending","ToolsRunning","Completed","Failed","Cancelled"];
  const user={Role:"user",Content:"为订单 A42 创建补发工单"};
  const call={ID:"c-17",Name:"create_ticket",Arguments:{order:"A42"}};
  const modelReply={Role:"assistant",ToolCalls:[call]};
  const toolReply={Role:"tool",ToolCallID:"c-17",Content:"ticket=T91"};
  const finalReply={Role:"assistant",Content:"已创建工单 T91"};
  let s,event,note,effect,decision;
  function start(){
    s={RunID:"r-demo",Phase:"Ready",Step:0,MaxSteps:2,Messages:[user],Pending:[],Result:"",Failure:""};
    event="New";note="宿主收到请求。下一步先记录 StartModel，再调用模型。";effect="尚未执行工具";decision="none";render();
  }
  function render(){
    $("phase-track").replaceChildren(...phases.map(phase=>{
      const item=document.createElement("span");item.textContent=phase;if(s.Phase===phase){item.className="active";item.setAttribute("aria-current","step");if(["Failed","Cancelled"].includes(phase))item.dataset.tone="warning";}return item;
    }));
    $("state-json").textContent=JSON.stringify(s,null,2);
    $("last-event").textContent=event;
    $("effect-state").textContent=effect;
    $("state-note").textContent=note;
    lab.querySelector(".state-display").dataset.tone=(["Failed","Cancelled"].includes(s.Phase)||event.includes("Err"))?"warning":"";
    const terminal=["Completed","Failed","Cancelled"].includes(s.Phase);
    $("state-next").disabled=terminal;
    $("state-next").textContent=({Ready:"StartModel",ModelRunning:"ModelReturned",ToolsPending:"StartTools",ToolsRunning:"ToolsReturned"})[s.Phase] || "已到终态";
    $("state-choice").disabled=s.Phase!=="ToolsRunning";
    $("invalid-event").disabled=terminal;
  }
  $("state-next").addEventListener("click",()=>{
    switch(s.Phase){
      case "Ready":
        if(s.Step>=s.MaxSteps){event="ErrMaxSteps";note="轮次预算耗尽，转换拒绝；原 State 不变。宿主需决定 Abort。";break;}
        s.Phase="ModelRunning";s.Step++;event="StartModel";note="轮次 +1；宿主在转换之后调用模型（纯状态机不做 I/O）。";break;
      case "ModelRunning":
        event="ModelReturned";
        if(s.Step===1){s.Messages.push(modelReply);s.Pending=[call];s.Phase="ToolsPending";note="模型提出工具请求，尚未执行。此处可以安排预检、审批或未来的保存。";}
        else{s.Messages.push(finalReply);s.Result=finalReply.Content;s.Phase="Completed";note="模型没有提出新工具请求，保存文本并正常结束；不等于外部业务必然成功。";}
        break;
      case "ToolsPending":
        s.Phase="ToolsRunning";event="StartTools";effect="已进入执行边界；真实结果尚未获知";note="状态先进入 ToolsRunning，再由宿主执行外部工具。选择正常回执、取消或回执丢失，观察边界。";break;
      case "ToolsRunning":
        decision=$("state-choice").value;
        if(decision==="wrong"){
          event="ToolsReturned（错 ID）→ ErrTransition";note="结果 ID 不匹配；拒绝整个转换，仍在 ToolsRunning，原 Pending/历史不变。";effect="外部工具可能已提交，收到的结果不可接受";break;
        }
        if(decision==="cancel"){s.Phase="Cancelled";s.Failure="cancelled";event="Cancel";effect="外部执行是否提交：未知";note="取消终止本 Run，不撤销工具副作用；迟到结果不能被当成已接纳历史。";}
        else if(decision==="lost"){s.Phase="Failed";s.Failure="receipt lost";event="Abort";effect="模拟外部系统：工单 T91 已提交；Runtime 无回执";note="教学夹具知道外部已写入，但 Runtime 只知道回执丢失。没有结果回填，不能安全自动重发。";}
        else{s.Messages.push(toolReply);s.Pending=[];s.Phase="Ready";effect="模拟：确认工单 T91 回执";event="ToolsReturned";note="数量、角色与调用 ID 匹配；整批结果回填，清空 Pending，下一轮看到工具结果。";}
        break;
    }render();
  });
  $("invalid-event").addEventListener("click",()=>{
    const before=s.Phase;
    event=before==="Ready"?"ToolsReturned → ErrTransition":"StartModel → ErrTransition";
    note="在 "+before+" 阶段发出了非法事件。验证失败，教学界面保留原 State（实际 Advance 返回零 State 与错误，宿主不得用零值覆盖当前状态）。";render();
  });
  $("state-reset").addEventListener("click",()=>{$("state-choice").value="ok";start();});
  start();
})();
