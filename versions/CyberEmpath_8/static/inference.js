const method=document.getElementById('method'),factor=document.getElementById('factor');
function update(){let corr=['pearson','spearman'].includes(method.value);document.getElementById('group-fields').hidden=corr;for(const key of ['age','nationality'])document.getElementById('choices-'+key).hidden=factor.value!==key;}
method.addEventListener('change',update);factor.addEventListener('change',update);update();
