"use strict";
(Array.isArray(self["webpackChunkcinecaptions_pro_remotion"]) ? self["webpackChunkcinecaptions_pro_remotion"] : (self["webpackChunkcinecaptions_pro_remotion"] = [])).push([[9521],{

/***/ 9521
(__unused_webpack___webpack_module__, __webpack_exports__, __webpack_require__) {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   scale: () => (/* binding */ scale)
/* harmony export */ });
/* harmony import */ var _index_8p04sssx_mjs__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(6359);
/* harmony import */ var _index_jax6y7mf_mjs__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(2640);
/* harmony import */ var _index_hhhd67tt_mjs__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(229);
/* harmony import */ var _index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_3__ = __webpack_require__(4075);
/* harmony import */ var remotion__WEBPACK_IMPORTED_MODULE_4__ = __webpack_require__(3947);





// src/scale/index.ts

var { createEffect } = remotion__WEBPACK_IMPORTED_MODULE_4__.Internals;
var scaleSchema = {
  scale: {
    type: "number",
    min: 0.1,
    max: 10,
    step: 0.1,
    default: 1,
    description: "Factor",
    hiddenFromList: false,
    defaultKeyframeOutput: "perceptual-scale"
  },
  horizontal: {
    type: "boolean",
    default: true,
    description: "Horizontal"
  },
  vertical: {
    type: "boolean",
    default: true,
    description: "Vertical"
  }
};
var resolve = (p) => ({
  scale: p.scale,
  horizontal: p.horizontal ?? true,
  vertical: p.vertical ?? true
});
var validateScaleParams = (params) => {
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertEffectParamsObject */ .db)(params, "Scale");
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertRequiredFiniteNumber */ .c1)(params.scale, "scale");
  if (typeof params.horizontal !== "undefined" && typeof params.horizontal !== "boolean") {
    throw new TypeError(`"horizontal" must be a boolean, but got ${JSON.stringify(params.horizontal)}`);
  }
  if (typeof params.vertical !== "undefined" && typeof params.vertical !== "boolean") {
    throw new TypeError(`"vertical" must be a boolean, but got ${JSON.stringify(params.vertical)}`);
  }
  const resolved = resolve(params);
  if (resolved.scale <= 0) {
    throw new TypeError(`"scale" must be greater than 0, but got ${JSON.stringify(resolved.scale)}`);
  }
};
var scale = createEffect({
  type: "dev.remotion.effects.scale",
  label: "scale()",
  documentationLink: "https://www.remotion.dev/docs/effects/scale",
  calculateKey: (params) => {
    const r = resolve(params);
    return `scale-${r.scale}-${r.horizontal}-${r.vertical}`;
  },
  implementations: {
    ...(0,_index_hhhd67tt_mjs__WEBPACK_IMPORTED_MODULE_2__/* .createRectTransformImplementations */ .y)("scale", (params, width, height) => {
      const r = resolve(params);
      const scaledWidth = width * (r.horizontal ? r.scale : 1);
      const scaledHeight = height * (r.vertical ? r.scale : 1);
      return {
        x: (width - scaledWidth) / 2,
        y: (height - scaledHeight) / 2,
        width: scaledWidth,
        height: scaledHeight
      };
    }),
    "2d": remotion__WEBPACK_IMPORTED_MODULE_4__.Internals.createEffectImplementation({
      setup: () => null,
      apply: ({ source, target, width, height, params }) => {
        const ctx = target.getContext("2d");
        if (!ctx) {
          throw new Error("Failed to acquire 2D context for scale effect. The canvas may have been assigned a different context type.");
        }
        const r = resolve(params);
        const scaleX = r.horizontal ? r.scale : 1;
        const scaleY = r.vertical ? r.scale : 1;
        if (scaleX === 1 && scaleY === 1) {
          ctx.clearRect(0, 0, width, height);
          ctx.drawImage(source, 0, 0, width, height);
          return;
        }
        ctx.clearRect(0, 0, width, height);
        ctx.save();
        const centerX = width / 2;
        const centerY = height / 2;
        ctx.translate(centerX, centerY);
        ctx.scale(scaleX, scaleY);
        ctx.translate(-centerX, -centerY);
        ctx.drawImage(source, 0, 0, width, height);
        ctx.restore();
      },
      cleanup: () => {
        return;
      }
    })
  },
  schema: scaleSchema,
  validateParams: validateScaleParams
});



/***/ }

}]);
//# sourceMappingURL=9521.bundle.js.map