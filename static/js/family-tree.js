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
    var connectorTimer=null;
    function cardPosition(node){
      var transform=node.style.transform||"";
      var match=transform.match(/translate\(\s*(-?[\d.]+)px\s*,\s*(-?[\d.]+)px\s*\)/);
      return match?{x:Number(match[1]),y:Number(match[2])}:null;
    }
    function pathEndpoints(path){
      var value=path.getAttribute("d")||"";
      var start=value.match(/^M\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)/);
      var end=value.match(/(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*$/);
      return start&&end?{
        start:{x:Number(start[1]),y:Number(start[2])},
        end:{x:Number(end[1]),y:Number(end[2])}
      }:null;
    }
    function isSamePoint(first,second){
      return Math.abs(first.x-second.x)<0.5&&Math.abs(first.y-second.y)<0.5;
    }
    function routeChildLinksToMothers(){
      var cardPositions={};
      window.d3.select(container).selectAll(".card_cont").each(function(datum){
        var position=cardPosition(this);
        if(position){cardPositions[datum.data.id]=position;}
      });
      var paths=Array.from(container.querySelectorAll(".links_view path.link"));
      paths.forEach(function(path){
        delete path.dataset.childId;
        delete path.dataset.connectedTo;
      });
      data.forEach(function(child){
        var mother=(child.rels.parents||[]).map(function(id){return peopleById[id];}).find(function(parent){
          return parent&&parent.data.gender==="F";
        });
        var childPosition=cardPositions[child.id];
        var motherPosition=mother&&cardPositions[mother.id];
        if(!childPosition||!motherPosition){return;}
        var path=paths.find(function(candidate){
          var endpoints=pathEndpoints(candidate);
          if(!endpoints){return false;}
          var childAtStart=isSamePoint(endpoints.start,childPosition);
          var childAtEnd=isSamePoint(endpoints.end,childPosition);
          var other=childAtStart?endpoints.end:(childAtEnd?endpoints.start:null);
          return other&&Math.abs(other.y-motherPosition.y)<0.5&&Math.abs(other.y-childPosition.y)>0.5;
        });
        if(!path){return;}
        var endpoints=pathEndpoints(path);
        var childAtStart=isSamePoint(endpoints.start,childPosition);
        var middleY=(childPosition.y+motherPosition.y)/2;
        path.setAttribute("d",childAtStart
          ?"M"+childPosition.x+","+childPosition.y+"L"+childPosition.x+","+middleY+"L"+motherPosition.x+","+middleY+"L"+motherPosition.x+","+motherPosition.y
          :"M"+motherPosition.x+","+motherPosition.y+"L"+motherPosition.x+","+middleY+"L"+childPosition.x+","+middleY+"L"+childPosition.x+","+childPosition.y
        );
        path.dataset.childId=child.id;
        path.dataset.connectedTo=mother.id;
      });
    }
    function scheduleMotherConnectors(){
      window.clearTimeout(connectorTimer);
      // family-chart trì hoãn hoạt ảnh theo độ sâu; đợi toàn bộ chuyển động
      // kết thúc để thư viện không ghi đè lại đường nối đã điều chỉnh.
      connectorTimer=window.setTimeout(routeChildLinksToMothers,1400);
    }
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
      lifespan.textContent=(person.data["wife label"]?person.data["wife label"]+" · ":"")+person.data.birthday;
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
      var related=(person.rels[relation]||[]).map(function(id){return peopleById[id];}).filter(Boolean);
      return relation==="spouses"?related:related.sort(compareChildrenByBirthYear);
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
    var cards=chart.setCardHtml().setCardDisplay([
      ["full name"],
      function(person){return (person.data["wife label"]?person.data["wife label"]+" · ":"")+person.data.birthday;}
    ]);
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
        node.dataset.personId=datum.data.id;
        node.setAttribute("aria-label",datum.data.data["full name"]+". "+datum.data.data.birthday+". Nhấn Enter để chọn hoặc mở hồ sơ.");
        if(node.dataset.keyboardReady){return;}
        node.dataset.keyboardReady="true";
        node.addEventListener("keydown",function(event){
          if(event.key!=="Enter"&&event.key!==" "){return;}
          event.preventDefault();
          activateCard(event,window.d3.select(node).datum());
        });
      });
      scheduleMotherConnectors();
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
