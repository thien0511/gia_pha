(function(){
  "use strict";
  var container=document.getElementById("FamilyChart");
  var dataElement=document.getElementById("familyChartData");
  var status=document.getElementById("familyChartStatus");
  var focusName=document.getElementById("treeFocusName");
  var branchExportLink=document.getElementById("treeBranchExportLink");
  var nearbySection=document.getElementById("nearbyRelationships");
  var nearbyInner=document.getElementById("focusTreeInner");
  if(!container||!dataElement||!window.f3){if(status){status.textContent="Không tải được cây tương tác. Quan hệ gần vẫn dùng được bên dưới.";}return;}
  var data=JSON.parse(dataElement.textContent||"[]");
  if(!data.length){status.textContent="Chưa có dữ liệu cây.";return;}
  var selectedId=container.dataset.focusId||data[0].id;
  try{
    var CARD_X_SPACING=165;
    var CARD_Y_SPACING=170;
    var SPOUSE_X_SPACING=135;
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
    function assignMotherLanes(routes){
      var routesByGeneration={};
      routes.forEach(function(route){
        var key=route.motherPosition.y+":"+route.childPosition.y;
        (routesByGeneration[key]||(routesByGeneration[key]=[])).push(route);
      });
      Object.keys(routesByGeneration).forEach(function(key){
        var generationRoutes=routesByGeneration[key];
        var mothers=[];
        generationRoutes.forEach(function(route){
          if(!mothers.some(function(mother){return mother.id===route.mother.id;})){
            mothers.push({id:route.mother.id,x:route.motherPosition.x});
          }
        });
        mothers.sort(function(first,second){return first.x-second.x;});
        generationRoutes.forEach(function(route){
          var motherIndex=mothers.findIndex(function(mother){return mother.id===route.mother.id;});
          var gap=route.childPosition.y-route.motherPosition.y;
          var laneY=mothers.length===1
            ?route.motherPosition.y+gap/2
            :route.motherPosition.y+gap*(0.3+(0.2*motherIndex/(mothers.length-1)));
          route.laneY=Math.round(laneY*1000)/1000;
        });
      });
    }
    function compactSpouseGroups(treeNodes){
      treeNodes.filter(function(person){return person.spouses&&person.spouses.length;}).forEach(function(person){
        var family=[person].concat(person.spouses).sort(function(first,second){return first.x-second.x;});
        var center=family.reduce(function(total,member){return total+member.x;},0)/family.length;
        var firstX=center-(SPOUSE_X_SPACING*(family.length-1)/2);
        family.forEach(function(member,index){member.x=firstX+SPOUSE_X_SPACING*index;});
      });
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
        delete path.dataset.motherLane;
      });
      var routes=[];
      data.forEach(function(child){
        var mother=(child.rels.parents||[]).map(function(id){return peopleById[id];}).find(function(parent){
          return parent&&parent.data.gender==="F";
        });
        var childPosition=cardPositions[child.id];
        var motherPosition=mother&&cardPositions[mother.id];
        if(!childPosition||!motherPosition){return;}
        routes.push({child:child,mother:mother,childPosition:childPosition,motherPosition:motherPosition});
      });
      assignMotherLanes(routes);
      var usedPaths=new Set();
      routes.forEach(function(route){
        var path=paths.find(function(candidate){
          if(usedPaths.has(candidate)){return false;}
          var endpoints=pathEndpoints(candidate);
          if(!endpoints){return false;}
          var childAtStart=isSamePoint(endpoints.start,route.childPosition);
          var childAtEnd=isSamePoint(endpoints.end,route.childPosition);
          var other=childAtStart?endpoints.end:(childAtEnd?endpoints.start:null);
          return other&&Math.abs(other.y-route.motherPosition.y)<0.5&&Math.abs(other.y-route.childPosition.y)>0.5;
        });
        if(!path){return;}
        usedPaths.add(path);
        var endpoints=pathEndpoints(path);
        var childAtStart=isSamePoint(endpoints.start,route.childPosition);
        path.setAttribute("d",childAtStart
          ?"M"+route.childPosition.x+","+route.childPosition.y+"L"+route.childPosition.x+","+route.laneY+"L"+route.motherPosition.x+","+route.laneY+"L"+route.motherPosition.x+","+route.motherPosition.y
          :"M"+route.motherPosition.x+","+route.motherPosition.y+"L"+route.motherPosition.x+","+route.laneY+"L"+route.childPosition.x+","+route.laneY+"L"+route.childPosition.x+","+route.childPosition.y
        );
        path.dataset.childId=route.child.id;
        path.dataset.connectedTo=route.mother.id;
        path.dataset.motherLane=String(route.laneY);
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
    function createPersonLink(person,isSelected,isSpouse,relationshipLabel){
      var link=document.createElement("a");
      link.className="tree-person"+(isSelected?" selected":"")+(isSpouse?" spouse":"");
      link.href=isSelected?"/people/"+encodeURIComponent(person.id)+"/":"?focus="+encodeURIComponent(person.id);
      var avatar=document.createElement("span");
      avatar.className="avatar";
      avatar.textContent=initialsFor(person.data["full name"]);
      var name=document.createElement("strong");
      name.textContent=person.data["full name"];
      var lifespan=document.createElement("small");
      var details=[];
      if(person.data["wife label"]){details.push(person.data["wife label"]);}
      details.push(person.data.birthday);
      if(person.data["memorial date"]){details.push(person.data["memorial date"]);}
      lifespan.textContent=details.join(" · ");
      link.append(avatar,name);
      if(relationshipLabel){
        var badge=document.createElement("span");
        badge.className="relationship-badge";
        badge.textContent=relationshipLabel;
        link.appendChild(badge);
      }
      link.appendChild(lifespan);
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
    function adoptiveParentLabel(parent){
      if(parent.data.gender==="M"){return "Cha nuôi";}
      if(parent.data.gender==="F"){return "Mẹ nuôi";}
      return "Cha/mẹ nuôi";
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
        parents.forEach(function(parent){
          var type=(person.data["parent relationship types"]||{})[parent.id];
          parentRow.appendChild(createPersonLink(
            parent,false,false,type==="adoptive"?adoptiveParentLabel(parent):""
          ));
        });
        nearbyInner.appendChild(parentRow);
        appendTreeLine();
      }
      appendGenerationLabel("Đang chọn");
      var selectedRow=document.createElement("div");
      selectedRow.className="tree-row";
      selectedRow.appendChild(createPersonLink(person,true,false,""));
      spouses.forEach(function(spouse){
        var marriageLine=document.createElement("span");
        marriageLine.className="marriage-line";
        selectedRow.append(marriageLine,createPersonLink(spouse,false,true,""));
      });
      nearbyInner.appendChild(selectedRow);
      if(children.length){
        appendTreeLine();
        appendGenerationLabel("Con cái");
        var childRow=document.createElement("div");
        childRow.className="tree-row tree-children";
        children.forEach(function(child){
          var type=(person.data["child relationship types"]||{})[child.id];
          childRow.appendChild(createPersonLink(child,false,false,type==="adoptive"?"Con nuôi":""));
        });
        nearbyInner.appendChild(childRow);
      }
      nearbySection.setAttribute("aria-label","Quan hệ quanh "+person.data["full name"]);
    }
    function updateBranchExportLink(id){
      if(!branchExportLink){return;}
      branchExportLink.href=branchExportLink.dataset.exportUrl+"?focus="+encodeURIComponent(id);
      branchExportLink.hidden=Boolean(container.dataset.rootId&&id===container.dataset.rootId);
    }
    var chart=window.f3.createChart("#FamilyChart",data)
      .setTransitionTime(350)
      .setCardXSpacing(CARD_X_SPACING)
      .setCardYSpacing(CARD_Y_SPACING)
      .setSingleParentEmptyCard(false)
      .setSortChildrenFunction(compareChildrenByBirthYear);
    chart.setBeforeUpdate(function(){compactSpouseGroups(chart.store.getTree().data);});
    var cards=chart.setCardHtml().setCardDisplay([
      ["full name"],
      function(person){
        var details=[];
        if(person.data["wife label"]){details.push(person.data["wife label"]);}
        if(person.data.adopted){details.push('<span class="relationship-badge family-card-badge">Con nuôi</span>');}
        details.push(person.data.birthday);
        if(person.data["memorial date"]){details.push(person.data["memorial date"]);}
        return details.join(" · ");
      }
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
      updateBranchExportLink(id);
      renderNearbyRelationships(id);
      status.textContent="Đang chọn "+fullName+". Chạm lại để mở hồ sơ.";
    }
    cards.setStyle("rect").setOnCardClick(activateCard);
    function linkIsAdoptive(link){
      var target=link&&link.target;
      if(!target||Array.isArray(target)||!target.data||!target.data.data){return false;}
      var relationshipTypes=target.data.data["parent relationship types"]||{};
      var sources=Array.isArray(link.source)?link.source:[link.source];
      return sources.some(function(source){
        return source&&source.data&&relationshipTypes[source.data.id]==="adoptive";
      });
    }
    chart.setAfterUpdate(function(){
      window.d3.select(container).selectAll(".link")
        .classed("adoptive-link",linkIsAdoptive);
      window.d3.select(container).selectAll(".card_cont").each(function(datum){
        var node=this;
        node.setAttribute("role","button");
        node.setAttribute("tabindex","0");
        node.dataset.personId=datum.data.id;
        var adoptedLabel=datum.data.data.adopted?". Con nuôi":"";
        var memorialLabel=datum.data.data["memorial date"]?". "+datum.data.data["memorial date"]:"";
        node.setAttribute("aria-label",datum.data.data["full name"]+adoptedLabel+". "+datum.data.data.birthday+memorialLabel+". Nhấn Enter để chọn hoặc mở hồ sơ.");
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
