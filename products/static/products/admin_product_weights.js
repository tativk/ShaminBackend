/* Show perfume-only pricing controls only when the selected category is perfume. */
(function () {
  'use strict';
  function initPerfumeWeightFields() {
    var category = document.getElementById('id_category');
    var weightInput = document.getElementById('id_price_10');
    if (!category || !weightInput) return;

    var fieldset = weightInput.closest('fieldset');
    if (!fieldset) return;

    function toggle() {
      fieldset.hidden = category.value !== 'perfume';
    }

    category.addEventListener('change', toggle);
    toggle();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initPerfumeWeightFields);
  } else {
    initPerfumeWeightFields();
  }
})();
