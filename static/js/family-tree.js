(function(){
  "use strict";
  var container=document.getElementById("FamilyChart");
  var dataElement=document.getElementById("familyChartData");
  var status=document.getElementById("familyChartStatus");
  var focusName=document.getElementById("treeFocusName");
  var branchExportLink=document.getElementById("treeBranchExportLink");
  var pdfExportButton=document.getElementById("treePdfExportButton");
  var biographySection=document.getElementById("selectedBiography");
  var biographyName=document.getElementById("selectedBiographyName");
  var biographyText=document.getElementById("selectedBiographyText");
  var nearbySection=document.getElementById("nearbyRelationships");
  var nearbyInner=document.getElementById("focusTreeInner");
  var EXPORT_FONT_FAMILY="Genealogy PDF Sans";
  var exportFontsPromise=null;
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
    function assignMotherLanes(routes,cards){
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
          var upperBottom=Math.max.apply(null,cards.filter(function(card){
            return Math.abs(card.center.y-route.motherPosition.y)<0.5;
          }).map(function(card){return card.center.y+card.height/2;}));
          var lowerTop=Math.min.apply(null,cards.filter(function(card){
            return Math.abs(card.center.y-route.childPosition.y)<0.5;
          }).map(function(card){return card.center.y-card.height/2;}));
          var laneRatio=mothers.length===1?0.5:(0.3+(0.2*motherIndex/(mothers.length-1)));
          var laneY=upperBottom+(lowerTop-upperBottom)*laneRatio;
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
      var cards=[];
      var cardsById={};
      window.d3.select(container).selectAll(".card_cont").each(function(datum){
        var position=cardPosition(this);
        var card=this.querySelector(".card-inner");
        if(!position||!card){return;}
        var metrics={
          id:datum.data.id,
          center:position,
          width:card.offsetWidth,
          height:card.offsetHeight
        };
        cards.push(metrics);
        cardsById[metrics.id]=metrics;
      });
      var paths=Array.from(container.querySelectorAll(".links_view path.link"));
      var routes=[];
      data.forEach(function(child){
        var parents=(child.rels.parents||[]).map(function(id){return peopleById[id];}).filter(Boolean);
        var mother=parents.find(function(parent){
          return parent&&parent.data.gender==="F";
        })||parents[0];
        var childCard=cardsById[child.id];
        var motherCard=mother&&cardsById[mother.id];
        if(!childCard||!motherCard){return;}
        routes.push({
          child:child,
          mother:mother,
          childPosition:childCard.center,
          motherPosition:motherCard.center,
          childCard:childCard,
          motherCard:motherCard
        });
      });
      assignMotherLanes(routes,cards);
      var usedPaths=new Set();
      routes.forEach(function(route){
        var path=paths.find(function(candidate){
          return !usedPaths.has(candidate)&&candidate.dataset.childId===route.child.id&&candidate.dataset.connectedTo===route.mother.id;
        })||paths.find(function(candidate){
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
        var childAtStart=path.dataset.childId===route.child.id
          ?path.dataset.childAtStart==="true"
          :isSamePoint(endpoints.start,route.childPosition);
        var childEdge=route.childPosition.y-route.childCard.height/2;
        var motherEdge=route.motherPosition.y+route.motherCard.height/2;
        path.setAttribute("d",childAtStart
          ?"M"+route.childPosition.x+","+childEdge+"L"+route.childPosition.x+","+route.laneY+"L"+route.motherPosition.x+","+route.laneY+"L"+route.motherPosition.x+","+motherEdge
          :"M"+route.motherPosition.x+","+motherEdge+"L"+route.motherPosition.x+","+route.laneY+"L"+route.childPosition.x+","+route.laneY+"L"+route.childPosition.x+","+childEdge
        );
        path.dataset.childId=route.child.id;
        path.dataset.connectedTo=route.mother.id;
        path.dataset.childAtStart=String(childAtStart);
        path.dataset.motherLane=String(route.laneY);
      });
      paths.filter(function(path){return !usedPaths.has(path)&&path.dataset.childId;}).forEach(function(path){
        delete path.dataset.childId;
        delete path.dataset.connectedTo;
        delete path.dataset.childAtStart;
        delete path.dataset.motherLane;
      });
      container.classList.add("connectors-ready");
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
    function renderBiography(id){
      var person=peopleById[id];
      if(!person||!biographySection||!biographyName||!biographyText){return;}
      biographyName.textContent=person.data["full name"];
      biographyText.textContent=(person.data.biography||"").trim()||"Chưa có thông tin tiểu sử.";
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
    function inlineComputedStyles(source,clone){
      var sourceNodes=[source].concat(Array.from(source.querySelectorAll("*")));
      var cloneNodes=[clone].concat(Array.from(clone.querySelectorAll("*")));
      sourceNodes.forEach(function(node,index){
        if(!(node instanceof Element)||!cloneNodes[index]){return;}
        var computed=window.getComputedStyle(node);
        var cssText=Array.from(computed).map(function(property){
          return property+":"+computed.getPropertyValue(property)+";";
        }).join("");
        cloneNodes[index].setAttribute("style",cssText);
      });
    }
    function bufferToBase64(buffer){
      var bytes=new Uint8Array(buffer);
      var binary="";
      var chunkSize=0x8000;
      for(var offset=0;offset<bytes.length;offset+=chunkSize){
        binary+=String.fromCharCode.apply(null,bytes.subarray(offset,offset+chunkSize));
      }
      return window.btoa(binary);
    }
    function loadExportFonts(){
      if(exportFontsPromise){return exportFontsPromise;}
      var sources=[
        {url:pdfExportButton&&pdfExportButton.dataset.fontRegularUrl,weight:"400"},
        {url:pdfExportButton&&pdfExportButton.dataset.fontMediumUrl,weight:"500"},
        {url:pdfExportButton&&pdfExportButton.dataset.fontBoldUrl,weight:"700"}
      ];
      exportFontsPromise=Promise.all(sources.map(function(source){
        if(!source.url){throw new Error("Thiếu font dùng để xuất PDF.");}
        return fetch(source.url).then(function(response){
          if(!response.ok){throw new Error("Không tải được font dùng để xuất PDF.");}
          return response.arrayBuffer();
        }).then(function(buffer){
          return {dataUrl:"data:font/ttf;base64,"+bufferToBase64(buffer),weight:source.weight};
        });
      }));
      return exportFontsPromise;
    }
    function createSvgElement(name){
      return document.createElementNS("http://www.w3.org/2000/svg",name);
    }
    function appendEmbeddedFonts(svg,fonts){
      var definitions=createSvgElement("defs");
      var style=createSvgElement("style");
      style.textContent=fonts.map(function(font){
        return "@font-face{font-family:'"+EXPORT_FONT_FAMILY+"';src:url('"+font.dataUrl+"') format('truetype');font-style:normal;font-weight:"+font.weight+";}";
      }).join("");
      definitions.appendChild(style);
      svg.insertBefore(definitions,svg.firstChild);
    }
    function currentTreeZoom(svg){
      var zoom=window.f3.handlers.getCurrentZoom(svg);
      if(!zoom||!Number.isFinite(zoom.k)||zoom.k<=0){
        throw new Error("Không xác định được tỉ lệ sơ đồ.");
      }
      return zoom;
    }
    function rectInTreeCoordinates(rect,svgRect,zoom){
      return {
        left:(rect.left-svgRect.left-zoom.x)/zoom.k,
        top:(rect.top-svgRect.top-zoom.y)/zoom.k,
        right:(rect.right-svgRect.left-zoom.x)/zoom.k,
        bottom:(rect.bottom-svgRect.top-zoom.y)/zoom.k,
        width:rect.width/zoom.k,
        height:rect.height/zoom.k
      };
    }
    function appendRoundedRect(group,rect,style){
      var outlineWidth=parseFloat(style.outlineWidth)||0;
      if(outlineWidth>0&&style.outlineStyle!=="none"){
        var outline=createSvgElement("rect");
        outline.setAttribute("x",String(rect.left-outlineWidth/2));
        outline.setAttribute("y",String(rect.top-outlineWidth/2));
        outline.setAttribute("width",String(rect.width+outlineWidth));
        outline.setAttribute("height",String(rect.height+outlineWidth));
        outline.setAttribute("rx",String((parseFloat(style.borderRadius)||0)+outlineWidth/2));
        outline.setAttribute("fill","none");
        outline.setAttribute("stroke",style.outlineColor);
        outline.setAttribute("stroke-width",String(outlineWidth));
        group.appendChild(outline);
      }
      var background=createSvgElement("rect");
      background.setAttribute("x",String(rect.left));
      background.setAttribute("y",String(rect.top));
      background.setAttribute("width",String(rect.width));
      background.setAttribute("height",String(rect.height));
      background.setAttribute("rx",String(parseFloat(style.borderRadius)||0));
      background.setAttribute("fill",style.backgroundColor);
      background.setAttribute("stroke",style.borderColor);
      background.setAttribute("stroke-width",String(parseFloat(style.borderWidth)||0));
      group.appendChild(background);
    }
    function appendElementText(group,element,svgRect,zoom){
      var walker=document.createTreeWalker(element,NodeFilter.SHOW_TEXT);
      var node;
      while((node=walker.nextNode())){
        var value=node.nodeValue||"";
        var style=window.getComputedStyle(node.parentElement);
        var runs=[];
        for(var index=0;index<value.length;index+=1){
          if(value.charAt(index)==="\n"){continue;}
          var range=document.createRange();
          range.setStart(node,index);
          range.setEnd(node,index+1);
          var rect=range.getBoundingClientRect();
          if(!rect.width&&!rect.height){continue;}
          var treeRect=rectInTreeCoordinates(rect,svgRect,zoom);
          var lineKey=Math.round(treeRect.top*2)/2;
          var last=runs[runs.length-1];
          if(!last||last.lineKey!==lineKey){
            last={lineKey:lineKey,characters:[]};
            runs.push(last);
          }
          last.characters.push({value:value.charAt(index),rect:treeRect});
        }
        runs.forEach(function(run){
          var firstVisible=run.characters.find(function(character){return !/\s/.test(character.value);});
          var textValue=run.characters.map(function(character){return character.value;}).join("").trim();
          if(!firstVisible||!textValue){return;}
          var fontSize=parseFloat(style.fontSize)||16;
          var lineHeight=parseFloat(style.lineHeight)||parseFloat(style.fontSize)*1.2||19.2;
          var text=createSvgElement("text");
          text.setAttribute("x",String(firstVisible.rect.left));
          text.setAttribute("y",String(firstVisible.rect.top+(lineHeight-fontSize)/2+fontSize*0.82));
          text.setAttribute("fill",style.color);
          text.setAttribute("stroke","none");
          text.setAttribute("font-family",EXPORT_FONT_FAMILY);
          text.setAttribute("font-size",String(fontSize));
          text.setAttribute("font-style",style.fontStyle);
          text.setAttribute("font-weight",style.fontWeight);
          text.textContent=textValue;
          group.appendChild(text);
        });
      }
    }
    function appendSvgCards(svg,clone,zoom){
      var svgRect=svg.getBoundingClientRect();
      var cardsGroup=createSvgElement("g");
      cardsGroup.setAttribute("class","exported_cards_view");
      container.querySelectorAll(".card-inner").forEach(function(cardInner){
        var cardGroup=createSvgElement("g");
        var cardRect=rectInTreeCoordinates(cardInner.getBoundingClientRect(),svgRect,zoom);
        var cardStyle=window.getComputedStyle(cardInner);
        appendRoundedRect(cardGroup,cardRect,cardStyle);
        cardInner.querySelectorAll(".relationship-badge").forEach(function(badge){
          appendRoundedRect(
            cardGroup,
            rectInTreeCoordinates(badge.getBoundingClientRect(),svgRect,zoom),
            window.getComputedStyle(badge)
          );
        });
        appendElementText(cardGroup,cardInner,svgRect,zoom);
        cardsGroup.appendChild(cardGroup);
      });
      clone.appendChild(cardsGroup);
    }
    function treeLayoutSignature(){
      return Array.from(container.querySelectorAll(".card_cont")).map(function(card){
        var inner=card.querySelector(".card-inner");
        return [
          card.style.transform,
          inner?inner.offsetWidth:0,
          inner?inner.offsetHeight:0
        ].join(":");
      }).join("|");
    }
    function waitForStableTreeLayout(){
      return new Promise(function(resolve,reject){
        var started=window.performance.now();
        var previousSignature="";
        var stableFrames=0;
        function checkLayout(){
          var signature=treeLayoutSignature();
          if(!signature){reject(new Error("Sơ đồ chưa hiển thị xong."));return;}
          if(container.classList.contains("connectors-ready")&&signature===previousSignature){
            stableFrames+=1;
          }else{
            stableFrames=0;
          }
          previousSignature=signature;
          if(stableFrames>=3){resolve();return;}
          if(window.performance.now()-started>=6000){
            reject(new Error("Sơ đồ chưa ổn định. Vui lòng thử lại."));
            return;
          }
          window.requestAnimationFrame(checkLayout);
        }
        window.requestAnimationFrame(checkLayout);
      });
    }
    function treeSnapshotBlob(exportFonts){
      var svg=container.querySelector("svg.main_svg");
      if(!svg){return Promise.reject(new Error("Không tìm thấy sơ đồ để xuất."));}
      var visibleNodes=Array.from(container.querySelectorAll(".card,.links_view path.link"));
      if(!visibleNodes.length){return Promise.reject(new Error("Sơ đồ chưa hiển thị xong."));}
      var svgRect=svg.getBoundingClientRect();
      var zoom=currentTreeZoom(svg);
      var bounds=visibleNodes.reduce(function(result,node){
        var rect=rectInTreeCoordinates(node.getBoundingClientRect(),svgRect,zoom);
        if(!rect.width&&!rect.height){return result;}
        result.left=Math.min(result.left,rect.left);
        result.top=Math.min(result.top,rect.top);
        result.right=Math.max(result.right,rect.right);
        result.bottom=Math.max(result.bottom,rect.bottom);
        return result;
      },{left:Infinity,top:Infinity,right:-Infinity,bottom:-Infinity});
      if(!Number.isFinite(bounds.left)){return Promise.reject(new Error("Không đo được sơ đồ."));}

      var padding=32;
      var naturalWidth=Math.max(1,Math.ceil(bounds.right-bounds.left+padding*2));
      var naturalHeight=Math.max(1,Math.ceil(bounds.bottom-bounds.top+padding*2));
      var maxSide=16000;
      var maxArea=58_000_000;
      var scale=Math.min(4,maxSide/naturalWidth,maxSide/naturalHeight,Math.sqrt(maxArea/(naturalWidth*naturalHeight)));
      scale=Math.max(0.2,scale);
      var rasterWidth=Math.max(1,Math.floor(naturalWidth*scale));
      var rasterHeight=Math.max(1,Math.floor(naturalHeight*scale));

      var clone=svg.cloneNode(true);
      inlineComputedStyles(svg,clone);
      var cloneView=clone.querySelector(".view");
      if(cloneView){
        cloneView.removeAttribute("transform");
        cloneView.style.setProperty("transform","none","important");
      }
      var viewportRect=Array.from(clone.children).find(function(child){
        return child.tagName&&child.tagName.toLowerCase()==="rect";
      });
      // Đây là lớp trong suốt mà family-chart dùng để bắt thao tác kéo/zoom.
      // CSS SVG toàn cục tạo stroke cho nó khi inline style để xuất ảnh, nên
      // phải loại bỏ khỏi bản sao thay vì chỉ đặt thuộc tính stroke="none".
      if(viewportRect){viewportRect.remove();}
      clone.setAttribute("xmlns","http://www.w3.org/2000/svg");
      clone.setAttribute("xmlns:xhtml","http://www.w3.org/1999/xhtml");
      clone.setAttribute("width",String(rasterWidth));
      clone.setAttribute("height",String(rasterHeight));
      clone.setAttribute("viewBox",[
        bounds.left-padding,bounds.top-padding,naturalWidth,naturalHeight
      ].join(" "));
      clone.setAttribute("preserveAspectRatio","xMinYMin meet");
      // inlineComputedStyles đã sao chép kích thước viewport hiện tại của SVG.
      // Trên điện thoại, một số bộ giải mã ảnh ưu tiên width/height trong style
      // hơn các thuộc tính SVG và kéo giãn ảnh theo viewport hẹp. Đồng bộ cả hai
      // nguồn kích thước để ảnh raster luôn giữ đúng tỉ lệ của cây tự nhiên.
      clone.style.setProperty("width",rasterWidth+"px","important");
      clone.style.setProperty("height",rasterHeight+"px","important");
      clone.style.setProperty("min-width","0","important");
      clone.style.setProperty("min-height","0","important");
      clone.style.setProperty("max-width","none","important");
      clone.style.setProperty("max-height","none","important");
      clone.style.setProperty("aspect-ratio","auto","important");
      clone.style.background="#FFFFFF";
      appendEmbeddedFonts(clone,exportFonts);
      appendSvgCards(svg,clone,zoom);

      var serialized=new XMLSerializer().serializeToString(clone);
      var sourceUrl=URL.createObjectURL(new Blob([serialized],{type:"image/svg+xml;charset=utf-8"}));
      return new Promise(function(resolve,reject){
        var image=new Image();
        image.onload=function(){
          URL.revokeObjectURL(sourceUrl);
          try{
            var canvas=document.createElement("canvas");
            canvas.width=rasterWidth;
            canvas.height=rasterHeight;
            var context=canvas.getContext("2d");
            context.fillStyle="#FFFFFF";
            context.fillRect(0,0,canvas.width,canvas.height);
            context.imageSmoothingEnabled=true;
            context.imageSmoothingQuality="high";
            context.drawImage(image,0,0,canvas.width,canvas.height);
            canvas.toBlob(function(blob){
              // Nhánh lớn được thu nhỏ để giữ canvas trong giới hạn trình duyệt.
              // DPI của PDF không được giảm theo tỉ lệ đó, nếu không backend
              // sẽ từ chối giá trị dưới 72. Khi scale < 1, giữ 72 DPI sẽ
              // thu kích thước trang PDF nhưng vẫn bảo toàn toàn bộ sơ đồ.
              if(blob){resolve({blob:blob,dpi:Math.max(72,72*scale)});}else{reject(new Error("Không tạo được ảnh sơ đồ."));}
            },"image/png");
          }catch(error){
            reject(error);
          }
        };
        image.onerror=function(){URL.revokeObjectURL(sourceUrl);reject(new Error("Không dựng được ảnh sơ đồ."));};
        image.src=sourceUrl;
      });
    }
    function filenameFromDisposition(header){
      var match=(header||"").match(/filename="?([^";]+)"?/i);
      return match?match[1]:"cay-gia-pha.pdf";
    }
    function exportVisibleTreePdf(){
      if(!pdfExportButton||pdfExportButton.disabled){return;}
      var originalText=pdfExportButton.textContent;
      pdfExportButton.disabled=true;
      pdfExportButton.textContent="Đang tạo PDF…";
      status.textContent="Đang chờ sơ đồ ổn định để tạo PDF…";
      var fontsReady=document.fonts&&document.fonts.ready?document.fonts.ready:Promise.resolve();
      Promise.all([fontsReady,loadExportFonts()]).then(function(results){
        return waitForStableTreeLayout().then(function(){return results[1];});
      }).then(function(exportFonts){
        routeChildLinksToMothers();
        return treeSnapshotBlob(exportFonts);
      }).then(function(snapshot){
        var formData=new FormData();
        formData.append("tree_image",snapshot.blob,"cay-gia-pha.png");
        formData.append("render_dpi",String(snapshot.dpi));
        formData.append("focus",selectedId);
        var csrfInput=document.querySelector("#treePdfCsrfToken input[name=csrfmiddlewaretoken]");
        return fetch(pdfExportButton.dataset.exportUrl,{
          method:"POST",
          body:formData,
          headers:csrfInput?{"X-CSRFToken":csrfInput.value}:{}
        });
      }).then(function(response){
        if(!response.ok){return response.text().then(function(message){throw new Error(message||"Không thể tạo PDF.");});}
        var filename=filenameFromDisposition(response.headers.get("Content-Disposition"));
        return response.blob().then(function(blob){return {blob:blob,filename:filename};});
      }).then(function(result){
        var url=URL.createObjectURL(result.blob);
        var link=document.createElement("a");
        link.href=url;
        link.download=result.filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.setTimeout(function(){URL.revokeObjectURL(url);},1000);
        status.textContent="Đã tạo PDF với font và cỡ chữ chuẩn.";
      }).catch(function(error){
        status.textContent="Không thể xuất PDF: "+error.message;
      }).finally(function(){
        pdfExportButton.disabled=false;
        pdfExportButton.textContent=originalText;
      });
    }
    var chart=window.f3.createChart("#FamilyChart",data)
      .setTransitionTime(350)
      .setCardXSpacing(CARD_X_SPACING)
      .setCardYSpacing(CARD_Y_SPACING)
      .setSingleParentEmptyCard(false)
      .setSortChildrenFunction(compareChildrenByBirthYear);
    chart.setBeforeUpdate(function(){
      container.classList.remove("connectors-ready");
      compactSpouseGroups(chart.store.getTree().data);
    });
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
      renderBiography(id);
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
    if(pdfExportButton){pdfExportButton.addEventListener("click",exportVisibleTreePdf);}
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
