(function(){
  "use strict";
  var container=document.getElementById("FamilyChart");
  var dataElement=document.getElementById("familyChartData");
  var status=document.getElementById("familyChartStatus");
  var focusName=document.getElementById("treeFocusName");
  var nearbySection=document.getElementById("nearbyRelationships");
  var nearbyInner=document.getElementById("focusTreeInner");
  if(!container||!dataElement||!window.f3){if(status){status.textContent="Không tải được cây tương tác. Quan hệ gần vẫn dùng được bên dưới.";}return;}
  var data=JSON.parse(dataElement.textContent||"[]");
  if(!data.length){status.textContent="Chưa có dữ liệu cây.";return;}
  var selectedId=container.dataset.focusId||data[0].id;
  try{
    function compareChildrenByBirthYear(first,second){
      var firstYear=first.data["birth year"];
      var secondYear=second.data["birth year"];
      if(firstYear==null&&secondYear!=null){return 1;}
      if(firstYear!=null&&secondYear==null){return -1;}
      if(firstYear!==secondYear){return (firstYear||0)-(secondYear||0);}
      return first.data["full name"].localeCompare(second.data["full name"],"vi");
    }
    var peopleById={};
    data.forEach(function(person){peopleById[person.id]=person;});
    function initialsFor(fullName){
      var parts=fullName.trim().split(/\s+/).filter(Boolean);
      return parts.slice(-2).map(function(part){return part.charAt(0);}).join("").toUpperCase()||"?";
    }
    function createPersonLink(person,isSelected,isSpouse){
      var link=document.createElement("a");
      link.className="tree-person"+(isSelected?" selected":"")+(isSpouse?" spouse":"");
      link.href=isSelected?"/people/"+encodeURIComponent(person.id)+"/":"?focus="+encodeURIComponent(person.id);
      var avatar=document.createElement("span");
      avatar.className="avatar";
      avatar.textContent=initialsFor(person.data["full name"]);
      var name=document.createElement("strong");
      name.textContent=person.data["full name"];
      var lifespan=document.createElement("small");
      lifespan.textContent=person.data.birthday;
      link.append(avatar,name,lifespan);
      return link;
    }
    function appendGenerationLabel(label){
      var element=document.createElement("p");
      element.className="generation-label";
      element.textContent=label;
      nearbyInner.appendChild(element);
    }
    function appendTreeLine(){
      var element=document.createElement("div");
      element.className="tree-line";
      nearbyInner.appendChild(element);
    }
    function relatedPeople(person,relation){
      return (person.rels[relation]||[]).map(function(id){return peopleById[id];}).filter(Boolean).sort(compareChildrenByBirthYear);
    }
    function renderNearbyRelationships(id){
      var person=peopleById[id];
      if(!person||!nearbySection||!nearbyInner){return;}
      var parents=relatedPeople(person,"parents");
      var spouses=relatedPeople(person,"spouses");
      var children=relatedPeople(person,"children");
      nearbyInner.replaceChildren();
      if(parents.length){
        appendGenerationLabel("Cha mẹ");
        var parentRow=document.createElement("div");
        parentRow.className="tree-row";
        parents.forEach(function(parent){parentRow.appendChild(createPersonLink(parent,false,false));});
        nearbyInner.appendChild(parentRow);
        appendTreeLine();
      }
      appendGenerationLabel("Đang chọn");
      var selectedRow=document.createElement("div");
      selectedRow.className="tree-row";
      selectedRow.appendChild(createPersonLink(person,true,false));
      spouses.forEach(function(spouse){
        var marriageLine=document.createElement("span");
        marriageLine.className="marriage-line";
        selectedRow.append(marriageLine,createPersonLink(spouse,false,true));
      });
      nearbyInner.appendChild(selectedRow);
      if(children.length){
        appendTreeLine();
        appendGenerationLabel("Con cái");
        var childRow=document.createElement("div");
        childRow.className="tree-row tree-children";
        children.forEach(function(child){childRow.appendChild(createPersonLink(child,false,false));});
        nearbyInner.appendChild(childRow);
      }
      nearbySection.setAttribute("aria-label","Quan hệ quanh "+person.data["full name"]);
    }
    var chart=window.f3.createChart("#FamilyChart",data).setTransitionTime(350).setSingleParentEmptyCard(false).setSortChildrenFunction(compareChildrenByBirthYear);
    var cards=chart.setCardHtml().setCardDisplay([["full name"],["birthday"]]);
    function activateCard(event,datum){
      var id=datum.data.id;
      if(selectedId===id){window.location.href="/people/"+id+"/";return;}
      var fullName=datum.data.data["full name"];
      selectedId=id;
      chart.updateMainId(id);
      chart.updateTree({initial:false});
      window.history.replaceState(null,"","?focus="+encodeURIComponent(id));
      if(focusName){focusName.textContent=fullName;}
      renderNearbyRelationships(id);
      status.textContent="Đang chọn "+fullName+". Chạm lại để mở hồ sơ.";
    }
    cards.setStyle("rect").setOnCardClick(activateCard);
    chart.setAfterUpdate(function(){
      window.d3.select(container).selectAll(".card_cont").each(function(datum){
        var node=this;
        node.setAttribute("role","button");
        node.setAttribute("tabindex","0");
        node.setAttribute("aria-label",datum.data.data["full name"]+". "+datum.data.data.birthday+". Nhấn Enter để chọn hoặc mở hồ sơ.");
        if(node.dataset.keyboardReady){return;}
        node.dataset.keyboardReady="true";
        node.addEventListener("keydown",function(event){
          if(event.key!=="Enter"&&event.key!==" "){return;}
          event.preventDefault();
          activateCard(event,window.d3.select(node).datum());
        });
      });
    });
    chart.updateMainId(selectedId);
    chart.updateTree({initial:true});
    status.textContent="Cây tương tác đã sẵn sàng.";
    document.querySelectorAll("[data-tree-zoom]").forEach(function(button){
      button.addEventListener("click",function(){
        var action=button.dataset.treeZoom;
        if(action==="reset"){chart.updateMainId(selectedId);chart.updateTree({initial:true});return;}
        var svg=container.querySelector("svg.main_svg");
        if(!svg){return;}
        var rect=svg.getBoundingClientRect();
        svg.dispatchEvent(new WheelEvent("wheel",{bubbles:true,cancelable:true,deltaY:action==="in"?-180:180,clientX:rect.left+rect.width/2,clientY:rect.top+rect.height/2}));
      });
    });
  }catch(error){
    status.textContent="Cây tương tác gặp lỗi. Quan hệ gần vẫn dùng được bên dưới.";
    console.error("family-chart:",error);
  }
}());
