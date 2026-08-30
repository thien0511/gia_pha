(function(){
  "use strict";
  document.querySelectorAll("[data-back]").forEach(function(button){
    button.addEventListener("click",function(){
      if(window.history.length>1){window.history.back();}else{window.location.href="/";}
    });
  });

  var tree=document.getElementById("focusTreeInner");
  if(tree){
    var scale=1;
    document.querySelectorAll("[data-tree-zoom]").forEach(function(button){
      button.addEventListener("click",function(){
        var action=button.dataset.treeZoom;
        if(action==="in"){scale=Math.min(1.2,scale+0.1);}
        if(action==="out"){scale=Math.max(0.8,scale-0.1);}
        if(action==="reset"){scale=1;tree.scrollIntoView({block:"center",behavior:"smooth"});}
        tree.style.transform="scale("+scale+")";
        tree.setAttribute("data-scale",Math.round(scale*100)+"%");
      });
    });
  }

  var relationshipFilterForm=document.querySelector("[data-relationship-filter-form]");
  if(relationshipFilterForm){
    var filterFieldNames=(relationshipFilterForm.dataset.filterFields||"")
      .split(",")
      .filter(Boolean);
    var filterFields=filterFieldNames
      .map(function(name){return relationshipFilterForm.elements[name];})
      .filter(Boolean);
    filterFields.forEach(function(field){
      field.addEventListener("change",function(){
        var params=new URLSearchParams();
        filterFields.forEach(function(filterField){
          if(filterField.value){params.set(filterField.name,filterField.value);}
        });
        window.location.search=params.toString();
      });
    });
  }

  var wizard=document.getElementById("childWizard");
  if(!wizard){return;}
  var step=1;
  var panels=Array.from(wizard.querySelectorAll("[data-step]"));
  var markers=Array.from(document.querySelectorAll("[data-marker]"));
  var previous=document.getElementById("wizardPrevious");
  var next=document.getElementById("wizardNext");
  var submit=document.getElementById("wizardSubmit");
  var father=document.getElementById("id_father");
  var mother=document.getElementById("id_mother");
  var motherChoiceHelp=document.getElementById("motherChoiceHelp");
  var motherChoicesElement=document.getElementById("motherChoicesData");

  if(father&&mother&&motherChoicesElement){
    var motherChoices=JSON.parse(motherChoicesElement.textContent);
    function updateMotherChoices(){
      var currentValue=mother.value;
      var choices=father.value
        ?(motherChoices.by_father[father.value]||[])
        :motherChoices.all;
      mother.replaceChildren(new Option("---------", ""));
      choices.forEach(function(choice){
        mother.add(new Option(choice.label,choice.value,false,choice.value===currentValue));
      });
      if(!choices.some(function(choice){return choice.value===currentValue;})){
        mother.value="";
      }
      if(motherChoiceHelp){
        motherChoiceHelp.textContent=father.value&&choices.length===0
          ?"Người cha này chưa có người vợ nào được khai báo."
          :"Khi đã chọn cha, danh sách chỉ gồm những người đã được khai báo là vợ của cha.";
      }
    }
    father.addEventListener("change",updateMotherChoices);
    updateMotherChoices();
  }

  function selectedText(id){
    var field=document.getElementById(id);
    return field&&field.selectedIndex>=0?field.options[field.selectedIndex].text:"Chưa xác định";
  }
  function updateConfirmation(){
    var name=document.getElementById("id_full_name").value.trim()||"Thành viên mới";
    var year=document.getElementById("id_birth_year").value||"chưa rõ";
    var gender=selectedText("id_gender");
    var parts=name.split(/\s+/).filter(Boolean);
    document.getElementById("confirmInitials").textContent=parts.slice(-2).map(function(item){return item[0];}).join("").toUpperCase()||"?";
    document.getElementById("confirmName").textContent=name;
    document.getElementById("confirmDetails").textContent="Sinh năm "+year+" · "+gender;
    document.getElementById("confirmRelationshipType").textContent=selectedText("id_relationship_type");
    document.getElementById("confirmFather").textContent=selectedText("id_father");
    document.getElementById("confirmMother").textContent=selectedText("id_mother");
  }
  function render(){
    panels.forEach(function(panel){panel.classList.toggle("active",Number(panel.dataset.step)===step);});
    markers.forEach(function(marker){var value=Number(marker.dataset.marker);marker.classList.toggle("current",value===step);marker.classList.toggle("complete",value<step);});
    previous.hidden=step===1;next.hidden=step===3;submit.hidden=step!==3;
    if(step===3){updateConfirmation();}
    window.scrollTo({top:0,behavior:"auto"});
  }
  next.addEventListener("click",function(){
    if(step===1&&!document.getElementById("id_full_name").value.trim()){
      document.getElementById("id_full_name").setCustomValidity("Vui lòng nhập họ và tên.");
      document.getElementById("id_full_name").reportValidity();
      document.getElementById("id_full_name").setCustomValidity("");return;
    }
    if(step===2&&!document.getElementById("id_father").value&&!document.getElementById("id_mother").value){
      document.getElementById("id_father").setCustomValidity("Cần chọn ít nhất cha hoặc mẹ.");
      document.getElementById("id_father").reportValidity();
      document.getElementById("id_father").setCustomValidity("");return;
    }
    step=Math.min(3,step+1);render();
  });
  previous.addEventListener("click",function(){step=Math.max(1,step-1);render();});
  render();
}());
