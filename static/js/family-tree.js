(function(){
  "use strict";
  var container=document.getElementById("FamilyChart");
  var dataElement=document.getElementById("familyChartData");
  var status=document.getElementById("familyChartStatus");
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
    var chart=window.f3.createChart("#FamilyChart",data).setTransitionTime(350).setSingleParentEmptyCard(false).setSortChildrenFunction(compareChildrenByBirthYear);
    var cards=chart.setCardHtml().setCardDisplay([["full name"],["birthday"]]);
    function activateCard(event,datum){
      var id=datum.data.id;
      if(selectedId===id){window.location.href="/people/"+id+"/";return;}
      selectedId=id;
      chart.updateMainId(id);
      chart.updateTree({initial:false});
      window.history.replaceState(null,"","?focus="+encodeURIComponent(id));
      status.textContent="Đang chọn "+datum.data.data["full name"]+". Chạm lại để mở hồ sơ.";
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
