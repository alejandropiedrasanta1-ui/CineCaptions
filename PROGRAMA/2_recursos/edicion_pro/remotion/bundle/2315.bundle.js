"use strict";
(Array.isArray(self["webpackChunkcinecaptions_pro_remotion"]) ? self["webpackChunkcinecaptions_pro_remotion"] : (self["webpackChunkcinecaptions_pro_remotion"] = [])).push([[2315],{

/***/ 2315
(__unused_webpack___webpack_module__, __webpack_exports__, __webpack_require__) {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   contrast: () => (/* binding */ contrast)
/* harmony export */ });
/* harmony import */ var _index_8p04sssx_mjs__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(6359);
/* harmony import */ var _index_jax6y7mf_mjs__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(2640);
/* harmony import */ var _index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(6787);
/* harmony import */ var _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__ = __webpack_require__(8197);
/* harmony import */ var _index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__ = __webpack_require__(4075);
/* harmony import */ var remotion__WEBPACK_IMPORTED_MODULE_5__ = __webpack_require__(3947);






// src/contrast.ts

var { createEffect } = remotion__WEBPACK_IMPORTED_MODULE_5__.Internals;
var contrastSchema = {
  amount: _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .colorMultiplierSchema */ .y0
};
var resolve = (p) => ({
  amount: p.amount ?? _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .DEFAULT_AMOUNT */ .PQ
});
var validateContrastParams = (params) => {
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__/* .assertEffectParamsObject */ .db)(params, "Contrast");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.amount, "amount");
  const { amount } = resolve(params);
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .validateNonNegative */ .XP)(amount, "amount");
};
var contrast = createEffect({
  type: "dev.remotion.effects.contrast",
  label: "contrast()",
  documentationLink: "https://www.remotion.dev/docs/effects/contrast",
  calculateKey: (params) => {
    const r = resolve(params);
    return `contrast-${r.amount}`;
  },
  implementations: {
    ...(0,_index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__/* .createColorMatrixImplementations */ .O)("contrast", (params) => {
      const { amount } = resolve(params);
      const factor = Math.min(amount, 256);
      return new Float32Array([
        factor,
        0,
        0,
        0,
        0,
        factor,
        0,
        0,
        0,
        0,
        factor,
        0,
        2,
        0,
        amount === 1 ? 1 : 0,
        0
      ]);
    }),
    "2d": remotion__WEBPACK_IMPORTED_MODULE_5__.Internals.createEffectImplementation({
      setup: () => null,
      apply: ({ source, target, width, height, params }) => {
        const ctx = target.getContext("2d");
        if (!ctx) {
          throw new Error("Failed to acquire 2D context for contrast effect. The canvas may have been assigned a different context type.");
        }
        const r = resolve(params);
        ctx.clearRect(0, 0, width, height);
        ctx.drawImage(source, 0, 0, width, height);
        if (r.amount === 1) {
          return;
        }
        const imageData = ctx.getImageData(0, 0, width, height);
        const { data } = imageData;
        const factor = r.amount;
        for (let i = 0;i < data.length; i += 4) {
          data[i] = (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .clampColorChannel */ .Oj)((data[i] - 128) * factor + 128);
          data[i + 1] = (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .clampColorChannel */ .Oj)((data[i + 1] - 128) * factor + 128);
          data[i + 2] = (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .clampColorChannel */ .Oj)((data[i + 2] - 128) * factor + 128);
        }
        ctx.putImageData(imageData, 0, 0);
      },
      cleanup: () => {
        return;
      }
    })
  },
  schema: contrastSchema,
  validateParams: validateContrastParams
});



/***/ }

}]);
//# sourceMappingURL=2315.bundle.js.map