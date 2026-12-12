export const samples = [
  ['paper', 'paper1.jpg'], ['cardboard', 'cardboard114.jpg'], ['plastic', 'plastic14.jpg'],
  ['metal', 'metal18.jpg'], ['glass', 'glass11.jpg']
];

export const strings = {
  en: {
    scan:'Scanner', guide:'Material guide', how:'How it works', about:'About the model',
    headline:'What’s it', accent:'made of?', subtitle:'Snap or upload a photo of one item to identify its material.',
    drop:'Drop a photo here', formats:'JPG, PNG or WebP · Up to 15 MB', upload:'Upload photo',
    camera:'Use camera', example:'Or try an example', privacy:'Your photos stay on this device.',
    paper:'Paper', cardboard:'Cardboard', plastic:'Plastic', metal:'Metal', glass:'Glass',
    again:'Scan another item', cancel:'Cancel', snap:'Take photo', flip:'Flip camera', close:'Close', menu:'Menu',
    prediction:'Predicted material', frame:'Center one item in the frame.', footer:'CampusSort · CS 441',
    loading:'Preparing the scanner…', loadingText:'The first scan loads the model on this device. This may take a few seconds.',
    scanning:'Identifying the material…', score:'model score', retry:'The scores are close. Try a clearer view of a single item.',
    caution:'This model always picks one of five materials. Check the label on mixed items before sorting.',
    fileError:'Choose a readable JPG, PNG or WebP photo up to 15 MB. Convert HEIC photos to JPG first.',
    failed:'The scanner could not load. Refresh the page in a current browser and try again.',
    noCamera:'Camera unavailable. Allow camera access in your browser or upload a photo instead.',
    sample:'Try a sample of', resultAlt:'Your selected item', ready:'Scanner ready',
    instructions:[
      ['Choose one item','Use a clear photo with one main material. Keep the object near the center and fill most of the frame.'],
      ['Look at the scores','The model compares five materials. A higher score indicates a stronger preference, not a guaranteed match.'],
      ['Check before sorting','The scanner identifies the likely material. Local recycling rules, coatings and contamination can change what belongs in each bin.']
    ],
    notes:{
      paper:'Thin, flexible sheets like newspapers, flyers and loose notebook pages.',
      cardboard:'Stiffer paperboard and corrugated boxes. Check the edge for a wavy layer.',
      plastic:'Lightweight bottles, tubs and packaging. Check for a resin code if the item looks like glass.',
      metal:'Drink cans, food tins and foil. Look for a rolled rim or a metallic surface.',
      glass:'Bottles and jars with a hard, smooth surface. Check the container markings to distinguish clear plastic.'
    },
    aboutText:[
      ['CampusSort','A CS 441 project for identifying the main material of one everyday item.'],
      ['Preview model','This ResNet-18 was fine-tuned on {count} TrashNet photos. The five examples come from the training data. Performance on independent campus photos has not been measured.'],
      ['Local processing','The ONNX model runs in your browser. Photos are kept in memory for the current scan and are never sent to a server.']
    ],
    trained:'This ResNet-18 was fine-tuned on {count} self-collected web training images. Test macro-F1 is 0.71, so expect mistakes, especially for plastic and metal. The examples are for demonstration only.',
    trainedTitle:'Web-image model'
  },
  zh: {
    scan:'材质识别',guide:'材质指南',how:'使用方法',about:'关于模型',headline:'这是什么',accent:'材质？',
    subtitle:'拍照或上传一张单件物品的照片，识别它的主要材质。',drop:'把照片拖到这里',
    formats:'JPG、PNG 或 WebP，最大 15 MB',upload:'上传照片',camera:'使用相机',example:'试试示例照片',
    privacy:'照片只在你的设备上处理。',paper:'纸张',cardboard:'纸板',plastic:'塑料',metal:'金属',glass:'玻璃',
    again:'识别下一件物品',cancel:'取消',snap:'拍照',flip:'切换镜头',close:'关闭',menu:'菜单',
    prediction:'预测材质',frame:'请将单件物品放在画面中央。',footer:'CampusSort · CS 441',
    loading:'正在准备识别…',loadingText:'首次识别需要在本机加载模型，可能要等几秒钟。',scanning:'正在识别材质…',
    score:'模型得分',retry:'结果较难区分，请对准一件物品重新拍摄。',caution:'模型只会从五类材质中选出一种。混合材质物品请先核对包装标识。',
    fileError:'请选择大小不超过 15 MB 的有效 JPG、PNG 或 WebP 照片。HEIC 请先转换为 JPG。',
    failed:'模型加载失败。请使用新版浏览器，刷新页面后重试。',noCamera:'无法打开相机。请检查浏览器的相机权限，或直接上传照片。',
    sample:'试用示例照片',resultAlt:'你选择的物品',ready:'可以开始识别',
    instructions:[
      ['画面中只放一件物品','选择主要由一种材质构成的物品。尽量让物品位于画面中央并占据画面的大部分。'],
      ['查看五种材质的得分','分数越高，代表模型越倾向于该材质。模型得分不能保证预测正确。'],
      ['投放前再核对','这里只识别主要材质。当地回收规则、表面涂层和污染情况都会影响实际投放方式。']
    ],
    notes:{
      paper:'较薄、可弯折的纸张，例如报纸、传单和笔记本内页。',
      cardboard:'硬纸板和瓦楞纸箱。可检查边缘是否有波浪状夹层。',
      plastic:'常见于轻质饮料瓶、塑料盒和包装。透明塑料可通过材质标识与玻璃区分。',
      metal:'易拉罐、食品罐和金属箔等。可观察卷边和金属光泽。',
      glass:'常见于玻璃瓶和玻璃罐。可核对容器标识，避免与透明塑料混淆。'
    },
    aboutText:[
      ['CampusSort','CS 441 课程项目，用一张照片识别单件日常物品的主要材质。'],
      ['预览模型','ResNet-18 在 {count} 张 TrashNet 照片上进行了微调。五张示例图均来自训练集，尚未在独立的校园实拍数据上评估。'],
      ['本地处理','ONNX 模型在浏览器中运行。照片只在本次识别时保存在内存里，不会上传到服务器。']
    ],
    trained:'ResNet-18 在 {count} 张自行收集的网络训练图片上进行了微调。测试集宏平均 F1 为 0.71，塑料和金属更容易认错。示例图仅用于功能演示。',trainedTitle:'网络图片模型'
  }
};
