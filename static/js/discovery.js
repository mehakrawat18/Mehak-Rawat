document.addEventListener("DOMContentLoaded",function(){
  const searchForm=document.getElementById("productSearchForm");
  const searchInput=document.getElementById("productSearchInput");
  const grid=document.getElementById("discoveryGrid");
  const title=document.getElementById("resultsTitle");
  const count=document.getElementById("resultsCount");
  const empty=document.getElementById("noProductResults");
  const askSearch=document.getElementById("askSearchWithLuna");
  if(!searchForm||!searchInput||!grid)return;
  let activeCategory="All";
  let lastQuery="";
  function normalise(value){return String(value||"").toLowerCase().replace(/[^a-z0-9 ]/g," ").replace(/\s+/g," ").trim();}
  function filterCards(){
    const query=normalise(searchInput.value);
    const cards=Array.from(grid.querySelectorAll(".discovery-card"));
    let visible=0;
    cards.forEach(function(card){
      const category=card.dataset.category||"";
      const terms=normalise((card.dataset.search||"")+" "+card.textContent);
      const categoryMatch=activeCategory==="All"||category===activeCategory;
      const queryMatch=!query||terms.includes(query)||query.split(" ").every(function(word){return terms.includes(word);});
      const show=categoryMatch&&queryMatch;
      card.hidden=!show;
      if(show)visible++;
    });
    title.textContent=query?"Search results":"Popular product searches";
    count.textContent=visible+" "+(visible===1?"guide":"guides");
    empty.hidden=visible!==0;
    lastQuery=searchInput.value.trim();
  }
  searchForm.addEventListener("submit",function(event){event.preventDefault();filterCards();if(!grid.querySelector(".discovery-card:not([hidden])"))askForSearch();});
  searchInput.addEventListener("input",filterCards);
  document.querySelectorAll(".category-chip").forEach(function(button){
    button.addEventListener("click",function(){
      document.querySelectorAll(".category-chip").forEach(function(chip){chip.classList.remove("active");});
      button.classList.add("active");
      activeCategory=button.dataset.category||"All";
      filterCards();
    });
  });
  function askForSearch(){
    const query=searchInput.value.trim();
    if(!query)return;
    if(window.LUNELLE_OPEN_LUNA)window.LUNELLE_OPEN_LUNA("Please research this beauty product or ingredient: "+query+". Explain what it is, common uses, key ingredients if known, how to follow its product directions, timing, precautions and who may find it suitable. Include retailer search links for India where possible, and clearly distinguish verified facts from anything uncertain.");
  }
  if(askSearch)askSearch.addEventListener("click",askForSearch);
  document.querySelectorAll("[data-ask]").forEach(function(button){
    button.addEventListener("click",function(){
      if(window.LUNELLE_OPEN_LUNA)window.LUNELLE_OPEN_LUNA(button.getAttribute("data-ask"));
    });
  });
  filterCards();
});